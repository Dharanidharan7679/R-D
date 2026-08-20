import 'dart:async';

import 'package:cloud_firestore/cloud_firestore.dart';

import 'package:flutter/material.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:smart_app/services/firebase_service.dart';
import 'package:smart_app/services/health_sync_service.dart';
import 'package:smart_app/services/ai_prediction_service.dart';

class DashboardScreen extends StatefulWidget {
  final BluetoothDevice device;

  const DashboardScreen({
    super.key,
    required this.device,
  });

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final FirebaseService _firebaseService = FirebaseService();
  final HealthSyncService _healthSyncService = HealthSyncService();

  String _connectionState = 'Connecting...';

  int _heartRate = 0;

  // ============================================================
  // LIVE BLE DATA
  // ============================================================

  int? _liveSteps;
  int? _liveSpo2;

  // Changed from String? to double?
  double? _liveSleepHours;

  int? _liveCalories;
  // int? _liveDistance;

  String? _liveBp;

  int? _liveStress;

  // HRV
  double? _liveHrv;

  // ============================================================
  // RAW BLE DUMPS
  // ============================================================

  final List<String> _rawBleLogs = [];

  // ============================================================
  // STEP DETECTION
  // ============================================================

  String? _lockedStepsUuid;
  int _lastPossibleSteps = -1;
  int _consecutiveValidSteps = 0;

  // DateTime? _lastFirebasePush = DateTime.now();


  // ============================================================
  // EXPLAINABLE AI (XAI)
  // ============================================================

  Map<String, dynamic>? _xaiData;
  StreamSubscription<DocumentSnapshot<Map<String, dynamic>>>? _xaiSubscription;

  // ============================================================
  // AI STRESS ANALYSIS
  // ============================================================

  Future<void> _showAIStressAnalysis() async {
    final String deviceId = widget.device.remoteId.str;

    // Show loading dialog while reading the latest AI result.
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) {
        return const AlertDialog(
          backgroundColor: Color(0xFF1E293B),
          content: Row(
            children: [
              SizedBox(
                width: 24,
                height: 24,
                child: CircularProgressIndicator(
                  color: Colors.cyanAccent,
                ),
              ),
              SizedBox(width: 20),
              Expanded(
                child: Text(
                  'Loading AI stress analysis...',
                  style: TextStyle(
                    color: Colors.white,
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );

    try {
      final AIPredictionService service = AIPredictionService();

      final Map<String, dynamic>? result =
          await service.getLatestPrediction(deviceId);

      if (!mounted) return;

      // Close loading dialog.
      Navigator.of(context, rootNavigator: true).pop();

      if (result == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'No AI prediction found. Run the Python AI prediction first.',
            ),
            behavior: SnackBarBehavior.floating,
          ),
        );
        return;
      }

      final double? predictedStress =
          _toDouble(result['predicted_stress']);

      final String stressLevel =
          result['stress_level']?.toString() ?? 'Unknown';

      final String model =
          result['model']?.toString() ?? 'XGBoost';

      final String modelVersion =
          result['model_version']?.toString() ?? 'Unknown';

      // ------------------------------------------------------------
      // CURRENT WATCH DATA
      //
      // The AI prediction is read from ai_predictions, but the values
      // displayed under "Health Data Used" must come from the current
      // watch data. We first use the live values already displayed on
      // this dashboard. If a live value is not available, we read the
      // latest health_data document from Firestore.
      // ------------------------------------------------------------

      Map<String, dynamic>? latestHealthData;

      try {
        final QuerySnapshot<Map<String, dynamic>> healthSnapshot =
            await FirebaseFirestore.instance
                .collection('users')
                .doc(deviceId)
                .collection('health_data')
                .orderBy('timestamp', descending: true)
                .limit(1)
                .get();

        if (healthSnapshot.docs.isNotEmpty) {
          latestHealthData = healthSnapshot.docs.first.data();
        }
      } catch (e) {
        debugPrint('Could not read latest health_data: $e');
      }

      final dynamic heartRate =
          _heartRate > 0
              ? _heartRate
              : latestHealthData?['heartRate'];

      final dynamic systolicBP =
          _liveBp != null && _liveBp!.contains('/')
              ? int.tryParse(_liveBp!.split('/').first)
              : latestHealthData?['systolicBP'];

      final dynamic diastolicBP =
          _liveBp != null && _liveBp!.contains('/')
              ? int.tryParse(_liveBp!.split('/').last)
              : latestHealthData?['diastolicBP'];

      final dynamic activitySteps =
          _liveSteps ?? latestHealthData?['activity'];

      final dynamic calories =
          _liveCalories ?? latestHealthData?['calories'];

      final Map<String, dynamic> shapValues =
          result['shap_values'] is Map
              ? Map<String, dynamic>.from(
                  result['shap_values'] as Map,
                )
              : <String, dynamic>{};

      final List<MapEntry<String, dynamic>> shapEntries =
          shapValues.entries.toList();

      shapEntries.sort((a, b) {
        final double aValue =
            (_toDouble(a.value) ?? 0).abs();
        final double bValue =
            (_toDouble(b.value) ?? 0).abs();

        return bValue.compareTo(aValue);
      });

      await showDialog<void>(
        context: context,
        builder: (context) {
          return AlertDialog(
            backgroundColor: const Color(0xFF1E293B),
            title: Row(
              children: [
                const Icon(
                  Icons.psychology,
                  color: Colors.cyanAccent,
                ),
                const SizedBox(width: 10),
                const Expanded(
                  child: Text(
                    'AI Stress Analysis',
                    style: TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
              ],
            ),
            content: SingleChildScrollView(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _buildAIResultSection(
                    title: 'Predicted Stress',
                    child: Text(
                      predictedStress != null
                          ? predictedStress.toStringAsFixed(2)
                          : 'N/A',
                      style: const TextStyle(
                        color: Colors.cyanAccent,
                        fontSize: 36,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),

                  const SizedBox(height: 18),

                  _buildAIResultSection(
                    title: 'Stress Level',
                    child: Text(
                      stressLevel.toUpperCase(),
                      style: TextStyle(
                        color: _stressLevelColor(stressLevel),
                        fontSize: 24,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),

                  const SizedBox(height: 20),

                  const Text(
                    'Current Watch Data',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 4),

                  const Text(
                    'Latest values from the connected watch / Firebase.',
                    style: TextStyle(
                      color: Colors.white54,
                      fontSize: 11,
                    ),
                  ),

                  const SizedBox(height: 10),

                  _buildAIDataRow(
                    'Heart Rate',
                    '${heartRate ?? 'N/A'} BPM',
                  ),

                  _buildAIDataRow(
                    'Blood Pressure',
                    '${systolicBP ?? 'N/A'} / '
                        '${diastolicBP ?? 'N/A'} mmHg',
                  ),

                  _buildAIDataRow(
                    'Activity',
                    '${activitySteps ?? 'N/A'} steps',
                  ),

                  _buildAIDataRow(
                    'Calories',
                    '${calories ?? 'N/A'} kcal',
                  ),

                  if (latestHealthData?['timestamp'] is Timestamp)
                    _buildAIDataRow(
                      'Data Time',
                      _formatHealthTimestamp(
                        latestHealthData!['timestamp'] as Timestamp,
                      ),
                    ),

                  const SizedBox(height: 20),

                  const Text(
                    'Top Contributing Features',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 10),

                  if (shapEntries.isEmpty)
                    const Text(
                      'No SHAP explanation available.',
                      style: TextStyle(
                        color: Colors.white70,
                      ),
                    ),

                  ...shapEntries.take(3).map((entry) {
                    final double value =
                        _toDouble(entry.value) ?? 0;

                    final String direction =
                        value >= 0
                            ? 'increased stress'
                            : 'reduced stress';

                    return Container(
                      margin: const EdgeInsets.only(
                        bottom: 10,
                      ),
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(
                          alpha: 0.06,
                        ),
                        borderRadius:
                            BorderRadius.circular(10),
                      ),
                      child: Row(
                        crossAxisAlignment:
                            CrossAxisAlignment.start,
                        children: [
                          Icon(
                            value >= 0
                                ? Icons.trending_up
                                : Icons.trending_down,
                            color: value >= 0
                                ? Colors.orangeAccent
                                : Colors.greenAccent,
                            size: 20,
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              '${_formatFeatureName(entry.key)}: '
                              '$direction '
                              '(${value.toStringAsFixed(4)})',
                              style: const TextStyle(
                                color: Colors.white70,
                                fontSize: 13,
                              ),
                            ),
                          ),
                        ],
                      ),
                    );
                  }),

                  const SizedBox(height: 10),

                  Text(
                    'Model: $model',
                    style: const TextStyle(
                      color: Colors.white54,
                      fontSize: 12,
                    ),
                  ),

                  const SizedBox(height: 4),

                  Text(
                    'Version: $modelVersion',
                    style: const TextStyle(
                      color: Colors.white54,
                      fontSize: 12,
                    ),
                  ),

                  const SizedBox(height: 12),

                  const Text(
                    'Note: This is an AI-predicted stress level, '
                    'not a medical diagnosis.',
                    style: TextStyle(
                      color: Colors.white38,
                      fontSize: 11,
                    ),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () {
                  Navigator.of(context).pop();
                },
                child: const Text(
                  'CLOSE',
                  style: TextStyle(
                    color: Colors.cyanAccent,
                  ),
                ),
              ),
            ],
          );
        },
      );
    } catch (e) {
      if (!mounted) return;

      // Close loading dialog if it is still open.
      if (Navigator.of(context, rootNavigator: true).canPop()) {
        Navigator.of(context, rootNavigator: true).pop();
      }

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'AI analysis failed: $e',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );

      debugPrint('AI STRESS ANALYSIS ERROR: $e');
    }
  }

  double? _toDouble(dynamic value) {
    if (value == null) return null;

    if (value is num) {
      return value.toDouble();
    }

    return double.tryParse(value.toString());
  }

  String _formatHealthTimestamp(Timestamp timestamp) {
    final DateTime localTime = timestamp.toDate().toLocal();

    final String hour =
        localTime.hour.toString().padLeft(2, '0');
    final String minute =
        localTime.minute.toString().padLeft(2, '0');
    final String second =
        localTime.second.toString().padLeft(2, '0');

    return '${localTime.day.toString().padLeft(2, '0')}/'
        '${localTime.month.toString().padLeft(2, '0')}/'
        '${localTime.year} $hour:$minute:$second';
  }

  Color _stressLevelColor(String level) {
    switch (level.toLowerCase()) {
      case 'low':
        return Colors.greenAccent;
      case 'moderate':
        return Colors.orangeAccent;
      case 'high':
        return Colors.redAccent;
      default:
        return Colors.white;
    }
  }

  String _formatFeatureName(String feature) {
    return feature
        .replaceAll('_', ' ')
        .split(' ')
        .map(
          (word) => word.isEmpty
              ? word
              : '${word[0].toUpperCase()}${word.substring(1)}',
        )
        .join(' ');
  }

  Widget _buildAIResultSection({
    required String title,
    required Widget child,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            color: Colors.white70,
            fontSize: 13,
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 5),
        child,
      ],
    );
  }

  Widget _buildAIDataRow(
    String title,
    String value,
  ) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 7),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Text(
              title,
              style: const TextStyle(
                color: Colors.white60,
                fontSize: 13,
              ),
            ),
          ),
          const SizedBox(width: 10),
          Flexible(
            child: Text(
              value,
              textAlign: TextAlign.right,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 13,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        ],
      ),
    );
  }

  // ============================================================
  // HEALTH TREND ANALYSIS
  // ============================================================

  Map<String, dynamic>? _healthTrendData;
  bool _loadingHealthTrend = false;

  // ============================================================
  // HEALTH ANOMALY DETECTION
  // ============================================================

  Map<String, dynamic>? _healthAnomalyData;
  bool _loadingHealthAnomaly = false;

  Future<void> _loadHealthAnomaly() async {
    if (!mounted) return;

    setState(() {
      _loadingHealthAnomaly = true;
    });

    try {
      final String deviceId = widget.device.remoteId.str;

      final DocumentSnapshot<Map<String, dynamic>> snapshot =
          await FirebaseFirestore.instance
              .collection('users')
              .doc(deviceId)
              .collection('health_anomalies')
              .doc('latest')
              .get();

      if (!mounted) return;

      setState(() {
        _healthAnomalyData =
            snapshot.exists ? snapshot.data() : null;
      });
    } catch (e) {
      debugPrint('HEALTH ANOMALY LOAD ERROR: $e');
    } finally {
      if (mounted) {
        setState(() {
          _loadingHealthAnomaly = false;
        });
      }
    }
  }

  double? _anomalyNumber(dynamic value) {
    if (value == null) return null;
    if (value is num) return value.toDouble();
    return double.tryParse(value.toString());
  }

  String _anomalyStatusText(dynamic value) {
    final String text = value?.toString().trim() ?? '';
    return text.isEmpty ? 'UNKNOWN' : text.toUpperCase();
  }

  Color _anomalyStatusColor(String status) {
    switch (status.toLowerCase()) {
      case 'normal':
        return Colors.greenAccent;
      case 'monitor':
      case 'warning':
        return Colors.orangeAccent;
      case 'attention':
      case 'critical':
      case 'anomaly':
        return Colors.redAccent;
      default:
        return Colors.white54;
    }
  }

  IconData _anomalyStatusIcon(String status) {
    switch (status.toLowerCase()) {
      case 'normal':
        return Icons.check_circle_outline;
      case 'monitor':
      case 'warning':
        return Icons.info_outline;
      case 'attention':
      case 'critical':
      case 'anomaly':
        return Icons.warning_amber_rounded;
      default:
        return Icons.help_outline;
    }
  }

  String _formatAnomalyMetric(
    String title,
    dynamic rawValue,
  ) {
    if (rawValue is! Map) return '';

    final Map<String, dynamic> value =
        Map<String, dynamic>.from(rawValue);

    final double? baseline = _anomalyNumber(value['baseline']);
    final double? current = _anomalyNumber(value['current']);
    final double? change = _anomalyNumber(value['change']);
    final String status =
        _anomalyStatusText(value['status'] ?? '');

    if (baseline == null && current == null && change == null) {
      return '';
    }

    final StringBuffer buffer = StringBuffer();

    if (baseline != null) {
      buffer.write('Baseline: ${baseline.toStringAsFixed(1)}');
    }

    if (current != null) {
      if (buffer.isNotEmpty) buffer.write('   ');
      buffer.write('Current: ${current.toStringAsFixed(1)}');
    }

    if (change != null) {
      if (buffer.isNotEmpty) buffer.write('   ');
      buffer.write(
        'Change: ${change >= 0 ? '+' : ''}${change.toStringAsFixed(1)}',
      );
    }

    if (status != 'UNKNOWN') {
      if (buffer.isNotEmpty) buffer.write('   ');
      buffer.write(status);
    }

    return buffer.toString();
  }

  Widget _buildHealthAnomalyCard() {
    final Map<String, dynamic>? data = _healthAnomalyData;

    final String overallStatus =
        _anomalyStatusText(data?['status']);

    final Color statusColor =
        _anomalyStatusColor(overallStatus);

    final double? overallBaseline =
        _anomalyNumber(data?['baseline']);

    final double? overallCurrent =
        _anomalyNumber(data?['current']);

    final double? overallChange =
        _anomalyNumber(data?['change']);

    final double? overallPercentage =
        _anomalyNumber(data?['percentage_change']);

    final List<Widget> metricRows = [];

    final List<String> metricKeys = [
      'heart_rate',
      'systolic_bp',
      'diastolic_bp',
      'activity_steps',
      'calories',
      'stress',
      'spo2',
    ];

    for (final String key in metricKeys) {
      final dynamic raw = data?[key];

      if (raw is Map) {
        final String details =
            _formatAnomalyMetric(_trendFeatureLabel(key), raw);

        if (details.isNotEmpty) {
          final Map<String, dynamic> item =
              Map<String, dynamic>.from(raw);

          final String itemStatus =
              _anomalyStatusText(item['status']);

          final Color itemColor =
              _anomalyStatusColor(itemStatus);

          metricRows.add(
            Container(
              margin: const EdgeInsets.only(bottom: 8),
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.04),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    itemStatus == 'NORMAL'
                        ? Icons.check_circle_outline
                        : Icons.warning_amber_rounded,
                    color: itemColor,
                    size: 20,
                  ),
                  const SizedBox(width: 9),
                  Expanded(
                    child: Column(
                      crossAxisAlignment:
                          CrossAxisAlignment.start,
                      children: [
                        Text(
                          _trendFeatureLabel(key),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          details,
                          style: const TextStyle(
                            color: Colors.white60,
                            fontSize: 10,
                            height: 1.3,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          );
        }
      }
    }

    return Container(
      margin: const EdgeInsets.only(bottom: 24),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [
            Color(0xFF172554),
            Color(0xFF111827),
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: statusColor.withValues(alpha: 0.22),
        ),
        boxShadow: [
          BoxShadow(
            color: statusColor.withValues(alpha: 0.08),
            blurRadius: 14,
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.health_and_safety,
                color: Colors.cyanAccent,
                size: 25,
              ),
              const SizedBox(width: 10),
              const Expanded(
                child: Text(
                  'HEALTH ANOMALY DETECTION',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.0,
                  ),
                ),
              ),
              IconButton(
                tooltip: 'Refresh health anomaly',
                onPressed: _loadingHealthAnomaly
                    ? null
                    : _loadHealthAnomaly,
                icon: _loadingHealthAnomaly
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.cyanAccent,
                        ),
                      )
                    : const Icon(
                        Icons.refresh,
                        color: Colors.cyanAccent,
                      ),
              ),
            ],
          ),

          const SizedBox(height: 5),

          Text(
            data == null
                ? 'No saved anomaly analysis found.'
                : 'Analysis generated from recent health measurements.',
            style: const TextStyle(
              color: Colors.white54,
              fontSize: 11,
            ),
          ),

          const SizedBox(height: 16),

          if (data != null) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: statusColor.withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: statusColor.withValues(alpha: 0.18),
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    _anomalyStatusIcon(overallStatus),
                    color: statusColor,
                    size: 27,
                  ),
                  const SizedBox(width: 10),
                  const Text(
                    'Overall Status',
                    style: TextStyle(
                      color: Colors.white70,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const Spacer(),
                  Text(
                    overallStatus,
                    style: TextStyle(
                      color: statusColor,
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ),

            if (overallCurrent != null ||
                overallBaseline != null ||
                overallChange != null ||
                overallPercentage != null) ...[
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.04),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Column(
                  children: [
                    if (overallBaseline != null)
                      _buildAIDataRow(
                        'Overall Baseline',
                        overallBaseline.toStringAsFixed(2),
                      ),
                    if (overallCurrent != null)
                      _buildAIDataRow(
                        'Overall Current',
                        overallCurrent.toStringAsFixed(2),
                      ),
                    if (overallChange != null)
                      _buildAIDataRow(
                        'Overall Change',
                        '${overallChange >= 0 ? '+' : ''}'
                        '${overallChange.toStringAsFixed(2)}',
                      ),
                    if (overallPercentage != null)
                      _buildAIDataRow(
                        'Percentage Change',
                        '${overallPercentage >= 0 ? '+' : ''}'
                        '${overallPercentage.toStringAsFixed(2)}%',
                      ),
                  ],
                ),
              ),
            ],

            if (metricRows.isNotEmpty) ...[
              const SizedBox(height: 16),
              const Text(
                'INDIVIDUAL METRICS',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 9),
              ...metricRows,
            ],

            if (data['current_timestamp'] != null) ...[
              const SizedBox(height: 8),
              _buildAIDataRow(
                'Analysis Time',
                data['current_timestamp'].toString(),
              ),
            ],

            const SizedBox(height: 12),
            const Text(
              'Note: Anomaly detection is for monitoring purposes and '
              'is not a medical diagnosis.',
              style: TextStyle(
                color: Colors.white38,
                fontSize: 10,
              ),
            ),
          ] else if (!_loadingHealthAnomaly) ...[
            const SizedBox(height: 8),
            const Text(
              'Run the health anomaly detection backend and tap refresh.',
              style: TextStyle(
                color: Colors.white54,
                fontSize: 12,
              ),
            ),
          ],
        ],
      ),
    );
  }

  // ============================================================
  // AI HEALTH INSIGHTS
  // ============================================================

  Map<String, dynamic>? _healthInsightData;
  bool _loadingHealthInsights = false;

  Future<void> _loadHealthInsights() async {
    if (!mounted) return;

    setState(() {
      _loadingHealthInsights = true;
    });

    try {
      final String deviceId = widget.device.remoteId.str;

      final DocumentSnapshot<Map<String, dynamic>> snapshot =
          await FirebaseFirestore.instance
              .collection('users')
              .doc(deviceId)
              .collection('health_insights')
              .doc('latest')
              .get();

      if (!mounted) return;

      setState(() {
        _healthInsightData =
            snapshot.exists ? snapshot.data() : null;
      });
    } catch (e) {
      debugPrint('AI HEALTH INSIGHTS LOAD ERROR: $e');
    } finally {
      if (mounted) {
        setState(() {
          _loadingHealthInsights = false;
        });
      }
    }
  }

  Color _insightStatusColor(String status) {
    switch (status.toLowerCase()) {
      case 'normal':
        return Colors.greenAccent;
      case 'monitor':
        return Colors.orangeAccent;
      case 'attention':
        return Colors.redAccent;
      default:
        return Colors.white54;
    }
  }

  IconData _insightStatusIcon(String status) {
    switch (status.toLowerCase()) {
      case 'normal':
        return Icons.check_circle;
      case 'monitor':
        return Icons.info;
      case 'attention':
        return Icons.warning_amber_rounded;
      default:
        return Icons.help_outline;
    }
  }

  Widget _buildAIHealthInsightsCard() {
    final Map<String, dynamic>? data = _healthInsightData;

    final String overallStatus =
        data?['overall_status']?.toString() ?? 'Unknown';

    final double? stressScore =
        _toDouble(data?['predicted_stress']);

    final String stressLevel =
        data?['stress_level']?.toString() ?? 'Unknown';

    final List<dynamic> insights =
        data?['insights'] is List
            ? data!['insights'] as List<dynamic>
            : <dynamic>[];

    final List<dynamic> warnings =
        data?['warnings'] is List
            ? data!['warnings'] as List<dynamic>
            : <dynamic>[];

    final List<dynamic> recommendations =
        data?['recommendations'] is List
            ? data!['recommendations'] as List<dynamic>
            : <dynamic>[];

    return Container(
      margin: const EdgeInsets.only(bottom: 24),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [
            Color(0xFF172554),
            Color(0xFF111827),
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: Colors.indigoAccent.withValues(alpha: 0.22),
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.indigoAccent.withValues(alpha: 0.08),
            blurRadius: 14,
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.auto_awesome,
                color: Colors.cyanAccent,
                size: 25,
              ),
              const SizedBox(width: 10),
              const Expanded(
                child: Text(
                  'AI HEALTH INSIGHTS',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.0,
                  ),
                ),
              ),
              IconButton(
                tooltip: 'Refresh AI health insights',
                onPressed: _loadingHealthInsights
                    ? null
                    : _loadHealthInsights,
                icon: _loadingHealthInsights
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.cyanAccent,
                        ),
                      )
                    : const Icon(
                        Icons.refresh,
                        color: Colors.cyanAccent,
                      ),
              ),
            ],
          ),
          const SizedBox(height: 5),
          Text(
            data == null
                ? 'No saved AI health insights found.'
                : 'Generated from AI stress prediction and health trends.',
            style: const TextStyle(
              color: Colors.white54,
              fontSize: 11,
            ),
          ),
          const SizedBox(height: 16),

          if (data != null) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: _insightStatusColor(overallStatus)
                    .withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: _insightStatusColor(overallStatus)
                      .withValues(alpha: 0.18),
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    _insightStatusIcon(overallStatus),
                    color: _insightStatusColor(overallStatus),
                    size: 27,
                  ),
                  const SizedBox(width: 10),
                  const Text(
                    'Overall Status',
                    style: TextStyle(
                      color: Colors.white70,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const Spacer(),
                  Text(
                    overallStatus.toUpperCase(),
                    style: TextStyle(
                      color: _insightStatusColor(overallStatus),
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ),

            if (stressScore != null) ...[
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.04),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Row(
                  children: [
                    const Icon(
                      Icons.psychology,
                      color: Colors.purpleAccent,
                      size: 25,
                    ),
                    const SizedBox(width: 10),
                    const Text(
                      'AI Stress',
                      style: TextStyle(
                        color: Colors.white70,
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const Spacer(),
                    Text(
                      '${stressScore.toStringAsFixed(2)} — '
                      '${stressLevel.toUpperCase()}',
                      style: TextStyle(
                        color: _stressLevelColor(stressLevel),
                        fontSize: 13,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
              ),
            ],

            if (insights.isNotEmpty) ...[
              const SizedBox(height: 18),
              const Text(
                'INSIGHTS',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 9),
              ...insights.map((item) {
                final String message =
                    item is Map
                        ? item['message']?.toString() ?? ''
                        : item.toString();

                if (message.isEmpty) {
                  return const SizedBox.shrink();
                }

                return _buildInsightBullet(
                  message,
                  Icons.insights,
                  Colors.cyanAccent,
                );
              }),
            ],

            if (warnings.isNotEmpty) ...[
              const SizedBox(height: 16),
              const Text(
                'WARNINGS',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 9),
              ...warnings.map(
                (item) => _buildInsightBullet(
                  item.toString(),
                  Icons.warning_amber_rounded,
                  Colors.orangeAccent,
                ),
              ),
            ],

            if (recommendations.isNotEmpty) ...[
              const SizedBox(height: 16),
              const Text(
                'RECOMMENDATIONS',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 9),
              ...recommendations.map(
                (item) => _buildInsightBullet(
                  item.toString(),
                  Icons.lightbulb_outline,
                  Colors.greenAccent,
                ),
              ),
            ],

            const SizedBox(height: 14),
            const Text(
              'Note: These AI insights are for monitoring purposes '
              'and are not a medical diagnosis.',
              style: TextStyle(
                color: Colors.white38,
                fontSize: 10,
              ),
            ),
          ] else if (!_loadingHealthInsights) ...[
            const SizedBox(height: 8),
            const Text(
              'Run generate_health_insights.py and tap refresh.',
              style: TextStyle(
                color: Colors.white54,
                fontSize: 12,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildInsightBullet(
    String message,
    IconData icon,
    Color color,
  ) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.04),
        borderRadius: BorderRadius.circular(11),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: color, size: 18),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              message,
              style: const TextStyle(
                color: Colors.white70,
                fontSize: 12,
                height: 1.35,
              ),
            ),
          ),
        ],
      ),
    );
  }


  Future<void> _loadHealthTrend() async {
    if (!mounted) return;

    setState(() {
      _loadingHealthTrend = true;
    });

    try {
      final String deviceId = widget.device.remoteId.str;

      final DocumentSnapshot<Map<String, dynamic>> snapshot =
          await FirebaseFirestore.instance
              .collection('users')
              .doc(deviceId)
              .collection('health_trends')
              .doc('latest')
              .get();

      if (!mounted) return;

      setState(() {
        _healthTrendData =
            snapshot.exists ? snapshot.data() : null;
      });
    } catch (e) {
      debugPrint('HEALTH TREND LOAD ERROR: $e');
    } finally {
      if (mounted) {
        setState(() {
          _loadingHealthTrend = false;
        });
      }
    }
  }

  String _trendText(dynamic value) {
    if (value == null) return 'Unknown';
    final String text = value.toString().trim();
    return text.isEmpty ? 'Unknown' : text;
  }

  Color _trendColor(String trend) {
    switch (trend.toLowerCase()) {
      case 'increasing':
      case 'increase':
        return Colors.orangeAccent;
      case 'decreasing':
      case 'decrease':
        return Colors.greenAccent;
      case 'stable':
        return Colors.cyanAccent;
      default:
        return Colors.white54;
    }
  }

  IconData _trendIcon(String trend) {
    switch (trend.toLowerCase()) {
      case 'increasing':
      case 'increase':
        return Icons.trending_up;
      case 'decreasing':
      case 'decrease':
        return Icons.trending_down;
      case 'stable':
        return Icons.trending_flat;
      default:
        return Icons.help_outline;
    }
  }

  String _trendFeatureLabel(String key) {
    switch (key) {
      case 'heart_rate':
      case 'heartRate':
        return 'Heart Rate';
      case 'systolic_bp':
      case 'systolicBP':
        return 'Systolic BP';
      case 'diastolic_bp':
      case 'diastolicBP':
        return 'Diastolic BP';
      case 'activity_steps':
      case 'activity':
        return 'Activity Steps';
      case 'calories':
        return 'Calories';
      case 'spo2':
        return 'Blood Oxygen';
      case 'hrv':
        return 'HRV';
      case 'sleep_hours':
      case 'sleepHours':
        return 'Sleep Hours';
      default:
        return _formatFeatureName(key);
    }
  }

  double? _trendNumber(dynamic value) {
    if (value == null) return null;
    if (value is num) return value.toDouble();
    return double.tryParse(value.toString());
  }

  Widget _buildHealthTrendCard() {
    final Map<String, dynamic>? data = _healthTrendData;

    final int increasing =
        int.tryParse(
          '${data?['increasing_count'] ?? data?['increasing'] ?? 0}',
        ) ?? 0;

    final int decreasing =
        int.tryParse(
          '${data?['decreasing_count'] ?? data?['decreasing'] ?? 0}',
        ) ?? 0;

    final int stable =
        int.tryParse(
          '${data?['stable_count'] ?? data?['stable'] ?? 0}',
        ) ?? 0;

    final String overall =
        _trendText(
          data?['overall_trend'] ?? data?['overallTrend'],
        );

    final dynamic rawFeatures = data?['features'];

    final Map<String, dynamic> features =
        rawFeatures is Map
            ? Map<String, dynamic>.from(rawFeatures)
            : <String, dynamic>{};

    final List<Widget> featureRows = [];

    for (final entry in features.entries) {
      final dynamic raw = entry.value;

      String trend = 'Unknown';
      dynamic first;
      dynamic latest;
      dynamic change;

      if (raw is Map) {
        final Map<String, dynamic> item =
            Map<String, dynamic>.from(raw);

        trend = _trendText(item['trend']);
        first = item['first'];
        latest = item['latest'] ?? item['last'];
        change = item['change'];
      } else {
        trend = _trendText(raw);
      }

      featureRows.add(
        _buildHealthTrendRow(
          _trendFeatureLabel(entry.key),
          trend,
          first: first,
          latest: latest,
          change: change,
        ),
      );
    }

    return Container(
      margin: const EdgeInsets.only(bottom: 24),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [
            Color(0xFF1E293B),
            Color(0xFF111827),
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: Colors.cyanAccent.withValues(alpha: 0.18),
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.cyanAccent.withValues(alpha: 0.08),
            blurRadius: 14,
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.insights,
                color: Colors.cyanAccent,
                size: 25,
              ),
              const SizedBox(width: 10),
              const Expanded(
                child: Text(
                  'HEALTH TREND ANALYSIS',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.0,
                  ),
                ),
              ),
              IconButton(
                tooltip: 'Refresh health trend',
                onPressed:
                    _loadingHealthTrend ? null : _loadHealthTrend,
                icon: _loadingHealthTrend
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.cyanAccent,
                        ),
                      )
                    : const Icon(
                        Icons.refresh,
                        color: Colors.cyanAccent,
                      ),
              ),
            ],
          ),

          const SizedBox(height: 5),

          Text(
            data == null
                ? 'No saved trend analysis found.'
                : 'Analysis generated from recent health records.',
            style: const TextStyle(
              color: Colors.white54,
              fontSize: 11,
            ),
          ),

          const SizedBox(height: 16),

          if (data != null) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: _trendColor(overall).withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: _trendColor(overall).withValues(alpha: 0.18),
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    _trendIcon(overall),
                    color: _trendColor(overall),
                    size: 26,
                  ),
                  const SizedBox(width: 10),
                  const Text(
                    'Overall Trend',
                    style: TextStyle(
                      color: Colors.white70,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const Spacer(),
                  Text(
                    overall.toUpperCase(),
                    style: TextStyle(
                      color: _trendColor(overall),
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 14),

            Row(
              children: [
                Expanded(
                  child: _buildTrendSummary(
                    'Increasing',
                    increasing,
                    Colors.orangeAccent,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _buildTrendSummary(
                    'Decreasing',
                    decreasing,
                    Colors.greenAccent,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _buildTrendSummary(
                    'Stable',
                    stable,
                    Colors.cyanAccent,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 16),

            if (featureRows.isNotEmpty) ...[
              const Text(
                'Individual Health Trends',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 10),
              ...featureRows,
            ] else
              const Text(
                'Trend summary is available, but individual feature details were not saved.',
                style: TextStyle(
                  color: Colors.white54,
                  fontSize: 12,
                ),
              ),

            if (data['sample_size'] != null) ...[
              const SizedBox(height: 12),
              Text(
                'Records analysed: ${data['sample_size']}',
                style: const TextStyle(
                  color: Colors.white38,
                  fontSize: 11,
                ),
              ),
            ],
          ] else if (!_loadingHealthTrend) ...[
            const SizedBox(height: 8),
            const Text(
              'Run the health trend analysis backend and tap refresh.',
              style: TextStyle(
                color: Colors.white54,
                fontSize: 12,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildTrendSummary(
    String title,
    int count,
    Color color,
  ) {
    return Container(
      padding: const EdgeInsets.symmetric(
        vertical: 10,
        horizontal: 8,
      ),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.07),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: color.withValues(alpha: 0.12),
        ),
      ),
      child: Column(
        children: [
          Text(
            '$count',
            style: TextStyle(
              color: color,
              fontSize: 20,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            title,
            textAlign: TextAlign.center,
            style: const TextStyle(
              color: Colors.white54,
              fontSize: 9,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildHealthTrendRow(
    String title,
    String trend, {
    dynamic first,
    dynamic latest,
    dynamic change,
  }) {
    final Color color = _trendColor(trend);

    String details = trend;

    final double? firstNumber = _trendNumber(first);
    final double? latestNumber = _trendNumber(latest);
    final double? changeNumber = _trendNumber(change);

    if (firstNumber != null && latestNumber != null) {
      details =
          '${firstNumber.toStringAsFixed(1)} → ${latestNumber.toStringAsFixed(1)}';

      if (changeNumber != null) {
        details +=
            '  (${changeNumber >= 0 ? '+' : ''}${changeNumber.toStringAsFixed(1)})';
      }
    }

    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(
        vertical: 10,
        horizontal: 10,
      ),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.04),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Icon(
            _trendIcon(trend),
            color: color,
            size: 20,
          ),
          const SizedBox(width: 9),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  details,
                  style: const TextStyle(
                    color: Colors.white54,
                    fontSize: 10,
                  ),
                ),
              ],
            ),
          ),
          Text(
            trend.toUpperCase(),
            style: TextStyle(
              color: color,
              fontSize: 10,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }

  // ============================================================
  // INIT
  // ============================================================

  @override
  void initState() {
    super.initState();

    // Load the latest backend health-trend analysis.
    _loadHealthTrend();

    // Load the latest health anomaly analysis.
    _loadHealthAnomaly();

    // Load the latest AI health insights.
    _loadHealthInsights();

    // Listen for the latest Explainable AI / SHAP result.
    _startXAIListener();

    widget.device.connectionState.listen(
      (BluetoothConnectionState state) {
        if (!mounted) return;

        setState(() {
          if (state == BluetoothConnectionState.connected) {
            _connectionState = 'Connected';
            _discoverServices();
          } else if (state == BluetoothConnectionState.disconnected) {
            _connectionState = 'Disconnected';
          } else {
            _connectionState = state.toString().split('.').last;
          }
        });
      },
    );
  }

  // ============================================================
  // DISPOSE
  // ============================================================

  @override
  void dispose() {
    _xaiSubscription?.cancel();
    super.dispose();
  }

  // ============================================================
  // WATCH NAME
  // ============================================================

  String get _watchName {
    if (widget.device.advName.isNotEmpty) {
      return widget.device.advName;
    }

    if (widget.device.platformName.isNotEmpty) {
      return widget.device.platformName;
    }

    return 'Unknown Watch';
  }

  // ============================================================
  // SEND LIVE DATA TO FIREBASE
  // ============================================================

  void _pushAllLiveDataToFirebase() {
    // _lastFirebasePush = DateTime.now();

    final Map<String, dynamic> metrics = {};

    // ------------------------------------------------------------
    // HEART RATE
    // ------------------------------------------------------------

    if (_heartRate > 0) {
      metrics['heartRate'] = _heartRate;
    }

    // ------------------------------------------------------------
    // SPO2
    // ------------------------------------------------------------

    if (_liveSpo2 != null) {
      metrics['spo2'] = _liveSpo2;
    }

    // ------------------------------------------------------------
    // BLOOD PRESSURE
    // ------------------------------------------------------------

    if (_liveBp != null) {
      final parts = _liveBp!.split('/');

      if (parts.length == 2) {
        final int? systolic = int.tryParse(parts[0]);
        final int? diastolic = int.tryParse(parts[1]);

        if (systolic != null && diastolic != null) {
          metrics['systolicBP'] = systolic;
          metrics['diastolicBP'] = diastolic;
        }
      }
    }

    // ------------------------------------------------------------
    // HRV
    // ------------------------------------------------------------

    if (_liveHrv != null) {
      metrics['hrv'] = _liveHrv;
    }

    // ------------------------------------------------------------
    // SLEEP
    // ------------------------------------------------------------

    if (_liveSleepHours != null) {
      metrics['sleepHours'] = _liveSleepHours;
    }

    // ------------------------------------------------------------
    // ACTIVITY / STEPS
    // ------------------------------------------------------------

    if (_liveSteps != null) {
      metrics['activity'] = _liveSteps;
    }

    // ------------------------------------------------------------
    // CALORIES
    // ------------------------------------------------------------

    if (_liveCalories != null) {
      metrics['calories'] = _liveCalories;
    }

    // ------------------------------------------------------------
    // STRESS
    // ------------------------------------------------------------

    if (_liveStress != null) {
      metrics['stress'] = _liveStress;
    }

    // ------------------------------------------------------------
    // SEND ONLY REAL AVAILABLE DATA
    // ------------------------------------------------------------

    if (metrics.isNotEmpty) {
      _firebaseService.pushSensorData(
        widget.device.remoteId.str,
        _watchName,
        metrics,
      );

      debugPrint('LIVE DATA SENT TO FIREBASE:');
      debugPrint(metrics.toString());
    }
  }

  // ============================================================
  // DISCOVER BLE SERVICES
  // ============================================================

  Future<void> _discoverServices() async {
    try {
      try {
        await widget.device.requestConnectionPriority(
          connectionPriorityRequest: ConnectionPriority.high,
        );
      } catch (e) {
        debugPrint("Could not request high priority: $e");
      }

      try {
        await widget.device.requestMtu(512);
      } catch (e) {
        debugPrint("Could not request MTU: $e");
      }

      final List<BluetoothService> services =
          await widget.device.discoverServices();

      debugPrint("Discovered ${services.length} services");

      for (var service in services) {
        final String serviceUuid = service.uuid.toString();

        for (var characteristic in service.characteristics) {
          final String charUuid =
              characteristic.uuid.toString().toUpperCase();

          if (characteristic.properties.notify ||
              characteristic.properties.indicate) {
            try {
              await characteristic.setNotifyValue(true);

              characteristic.onValueReceived.listen(
                (value) {
                  // ------------------------------------------------
                  // HEART RATE
                  // ------------------------------------------------

                  if (charUuid.contains("2A37")) {
                    _parseHeartRateData(value);
                  }

                  // ------------------------------------------------
                  // BLOOD PRESSURE
                  // ------------------------------------------------

                  else if (charUuid.contains("2A35")) {
                    _parseBloodPressureData(value);
                  }

                  // ------------------------------------------------
                  // SPO2
                  // ------------------------------------------------

                  else if (charUuid.contains("2A5E") ||
                      charUuid.contains("2A5F")) {
                    _parseSpo2Data(value);
                  }

                  // ------------------------------------------------
                  // PROPRIETARY SMARTWATCH DATA
                  // ------------------------------------------------

                  else {
                    _parseProprietaryData(
                      charUuid,
                      value,
                    );
                  }

                  // ------------------------------------------------
                  // RAW BLE LOG
                  // ------------------------------------------------

                  _logRawData(
                    serviceUuid,
                    charUuid,
                    value,
                  );
                },
              );
            } catch (e) {
              debugPrint("Failed to subscribe to $charUuid: $e");
            }
          }
        }
      }
    } catch (e) {
      debugPrint("Error discovering services: $e");
    }
  }

  // ============================================================
  // RAW BLE DATA
  // ============================================================

  void _logRawData(
    String serviceUuid,
    String charUuid,
    List<int> value,
  ) {
    if (value.isEmpty) return;

    final String hex = value
        .map(
          (b) => b
              .toRadixString(16)
              .padLeft(2, '0')
              .toUpperCase(),
        )
        .join(' ');

    if (mounted) {
      setState(() {
        _rawBleLogs.insert(
          0,
          "[$charUuid] $hex",
        );

        if (_rawBleLogs.length > 50) {
          _rawBleLogs.removeLast();
        }
      });
    }

    _firebaseService.pushRawBleDump(
      widget.device.remoteId.str,
      _watchName,
      serviceUuid,
      charUuid,
      hex,
    );
  }

  // ============================================================
  // HEART RATE
  // ============================================================

  void _parseHeartRateData(List<int> value) {
    if (value.length < 2) return;

    try {
      final int flags = value[0];

      // Bit 0:
      // 0 = 8-bit heart rate
      // 1 = 16-bit heart rate

      final bool is16Bit = (flags & 0x01) != 0;

      int heartRate;

      if (is16Bit) {
        if (value.length < 3) return;

        heartRate = value[1] | (value[2] << 8);
      } else {
        heartRate = value[1];
      }

      debugPrint(
        "HEART RATE PACKET: "
        "${value.map((b) => b.toRadixString(16).padLeft(2, '0')).join(' ')}",
      );

      debugPrint(
        "Decoded Heart Rate: $heartRate BPM",
      );

      if (heartRate <= 0 || heartRate > 250) {
        debugPrint(
          "Invalid heart rate: $heartRate",
        );
        return;
      }

      if (!mounted) return;

      setState(() {
        _heartRate = heartRate;
      });

      _pushAllLiveDataToFirebase();
    } catch (e) {
      debugPrint("Error parsing heart rate: $e");
    }
  }

  // ============================================================
  // BLOOD PRESSURE
  // ============================================================

  void _parseBloodPressureData(List<int> value) {
    if (value.isEmpty) return;

    try {
      if (value.length >= 5) {
        final int sys = value[1];
        final int dia = value[3];

        if (sys > 0 && dia > 0) {
          if (mounted) {
            setState(() {
              // HEURISTIC: Many watches incorrectly send SpO2 over the BP channel 
              // by duplicating the value (e.g., 98/98) or appending it.
              if (sys == dia && sys >= 85 && sys <= 100) {
                _liveSpo2 = sys; // Intercept as SpO2
              } else if (dia == 0 && sys >= 85 && sys <= 100) {
                _liveSpo2 = sys;
              } else {
                _liveBp = "$sys/$dia";
              }
              
              // Also check if SpO2 is bundled at the end of the payload
              for (int i = 4; i < value.length; i++) {
                 if (value[i] >= 85 && value[i] <= 100) {
                    _liveSpo2 = value[i];
                 }
              }
            });

            _pushAllLiveDataToFirebase();
          }
        }
      }
    } catch (e) {
      debugPrint("Error parsing BP: $e");
    }
  }

  // ============================================================
  // SPO2
  // ============================================================

  void _parseSpo2Data(List<int> value) {
    if (value.isEmpty) return;

    try {
      int spo2 = 0;

      for (int i = 0; i < value.length; i++) {
        if (value[i] >= 85 && value[i] <= 100) {
          spo2 = value[i];
          break;
        }
      }

      if (spo2 > 0) {
        if (mounted) {
          setState(() {
            _liveSpo2 = spo2;
          });

          _pushAllLiveDataToFirebase();
        }
      }
    } catch (e) {
      debugPrint("Error parsing SpO2: $e");
    }
  }

  // ============================================================
  // PROPRIETARY WATCH DATA
  // ============================================================

  void _parseProprietaryData(
    String charUuid,
    List<int> value,
  ) {
    if (value.isEmpty) return;

    try {
      if (mounted) {
        setState(() {
          bool isFeEa = (value.length >= 4 && value[0] == 0xFE && value[1] == 0xEA);
          int cmd = isFeEa ? value[2] : -1;

          // --------------------------------------------------------
          // 1. MOYOUNG / DA FIT PROTOCOL (FE EA ...)
          // --------------------------------------------------------
          if (isFeEa) {
            int cmd = value[2];

            // HEART RATE (Command 0x07)
            if (cmd == 0x07 && value.length >= 5) {
              int hr = value[4];
              if (hr > 30 && hr <= 250) {
                _heartRate = hr;
              }
            }
            
            // BLOOD OXYGEN / SpO2 (Command 0x14, 0x12, 0x22, 0x11)
            else if ((cmd == 0x14 || cmd == 0x12 || cmd == 0x22 || cmd == 0x11) && value.length >= 5) {
              int spo2 = value[4];
              if (spo2 >= 85 && spo2 <= 100) {
                _liveSpo2 = spo2;
              } else if (value.length >= 6) {
                // Sometimes SpO2 is at byte 5
                int spo2Alt = value[5];
                if (spo2Alt >= 85 && spo2Alt <= 100) {
                  _liveSpo2 = spo2Alt;
                }
              }
            }

            // BLOOD PRESSURE (Command 0x20, 0x21)
            else if ((cmd == 0x20 || cmd == 0x21) && value.length >= 6) {
              int systolic = value[4];
              int diastolic = value[5];
              
              // HEURISTIC: Check if SpO2 is sent inside BP packet
              if (systolic == diastolic && systolic >= 85 && systolic <= 100) {
                _liveSpo2 = systolic;
              } else if (systolic >= 85 && systolic <= 100 && (diastolic == 0 || diastolic == 99)) {
                _liveSpo2 = systolic;
              } else if (systolic > 50 && diastolic > 30 && systolic <= 200 && diastolic <= 150) {
                _liveBp = "$systolic/$diastolic";
              }
              
              // Check remaining bytes for bundled SpO2
              for (int i = 6; i < value.length; i++) {
                if (value[i] >= 85 && value[i] <= 100) {
                  _liveSpo2 = value[i];
                }
              }
            }

            // STEPS (Command 0x24 or similar, if sent via FE EA)
            else if (cmd == 0x24 && value.length >= 6) {
              int possibleSteps = (value[4] << 8) | value[3];
              if (possibleSteps > 0 && possibleSteps < 100000) {
                 _liveSteps = possibleSteps;
              }
            }
            
            // STRESS (Command 0x28, 0x18, 0x0B are common Da Fit stress commands)
            else if ((cmd == 0x28 || cmd == 0x18 || cmd == 0x0B) && value.length >= 5) {
              int possibleStress = value[4];
              if (possibleStress > 0 && possibleStress <= 100) {
                _liveStress = possibleStress;
              } else if (value.length >= 6) {
                int altStress = value[5];
                if (altStress > 0 && altStress <= 100) {
                  _liveStress = altStress;
                }
              }
            }
            
            // AGGRESSIVE FE EA CATCH-ALL FOR SPO2 REMOVED to prevent mingling
          }

          // --------------------------------------------------------
          // 2. STANDARD STEP/CALORIE PACKETS (8+ BYTES)
          // --------------------------------------------------------
          if (value.length >= 8 && value[0] != 0xFE) { 
            // Steps usually at bytes 4 and 5
            int possibleSteps = (value[5] << 8) | value[4];

            if (possibleSteps > 0 && possibleSteps < 100000) {
              if (_lockedStepsUuid == null || _lockedStepsUuid == charUuid) {
                if (_lastPossibleSteps != -1) {
                  int diff = (possibleSteps - _lastPossibleSteps).abs();
                  // Allow slightly larger jumps or identical values
                  if (diff <= 50) {
                    _consecutiveValidSteps++;
                    if (_consecutiveValidSteps >= 1) {
                      _lockedStepsUuid = charUuid;
                      _liveSteps = possibleSteps;
                    }
                  } else {
                    _consecutiveValidSteps = 0;
                  }
                }
                _lastPossibleSteps = possibleSteps;
              }
            }

            // Calories usually at bytes 6 and 7
            int possibleCalories = (value[7] << 8) | value[6];
            if (possibleCalories > 0 && possibleCalories < 10000) {
              _liveCalories = possibleCalories;
            }

            // Safe Stress & SpO2 Check within large packets
            // To avoid mingling, we only check byte 1, 2, or 3. 
            // Stress is typically 11-84 (or up to 100, but we'll separate ranges to avoid mingling)
            for (int i = 1; i <= 3; i++) {
              if (value[i] > 10 && value[i] <= 84) {
                _liveStress = value[i];
              } else if (value[i] >= 85 && value[i] <= 100) {
                _liveSpo2 = value[i];
              }
            }
          }
          // --------------------------------------------------------
          // 3. SINGLE BYTE OR SHORT PACKET STRESS/SPO2 FALLBACK
          // --------------------------------------------------------
          else if (value.isNotEmpty && value.length <= 4 && value[0] != 0xFE) {
            // If the watch sends data on a dedicated characteristic as a single byte
            int possibleVal = value.last;
            if (possibleVal > 10 && possibleVal <= 84) {
              _liveStress = possibleVal;
            } else if (possibleVal >= 85 && possibleVal <= 100) {
              _liveSpo2 = possibleVal;
            }
          }
          
          // AGGRESSIVE SPO2 GREEDY LOOP REMOVED to prevent mingling
          // --------------------------------------------------------
        });

        _pushAllLiveDataToFirebase();
      }
    } catch (e) {
      debugPrint(
        "Error parsing proprietary data: $e",
      );
    }
  }

  // ============================================================
  // EXPLAINABLE AI / SHAP
  // ============================================================

  void _startXAIListener() {
    final String deviceId = widget.device.remoteId.str;

    _xaiSubscription = FirebaseFirestore.instance
        .collection('users')
        .doc(deviceId)
        .collection('explainable_ai')
        .doc('latest')
        .snapshots()
        .listen(
      (snapshot) {
        if (!mounted) return;

        setState(() {
          _xaiData = snapshot.exists ? snapshot.data() : null;
        });

        debugPrint(
          'XAI UPDATED: ${snapshot.exists ? snapshot.data() : 'NO DATA'}',
        );
      },
      onError: (error) {
        debugPrint('XAI LISTENER ERROR: $error');
      },
    );
  }

  Map<String, dynamic> _xaiShapValues(Map<String, dynamic> data) {
    final dynamic raw = data['shap_values'] ?? data['shapValues'];

    if (raw is Map) {
      return Map<String, dynamic>.from(raw);
    }

    final dynamic rawFeatures =
        data['feature_explanations'] ?? data['features'];

    if (rawFeatures is List) {
      final Map<String, dynamic> result = {};

      for (final item in rawFeatures) {
        if (item is Map) {
          final String name =
              item['feature']?.toString() ??
              item['name']?.toString() ??
              '';

          if (name.isEmpty) continue;

          result[name] =
              item['shap'] ??
              item['shap_value'] ??
              item['shapValue'] ??
              0;
        }
      }

      return result;
    }

    return <String, dynamic>{};
  }

  Map<String, dynamic> _xaiFeatureValues(Map<String, dynamic> data) {
    final dynamic raw =
        data['feature_values'] ??
        data['featureValues'] ??
        data['input_features'] ??
        data['inputFeatures'];

    if (raw is Map) {
      return Map<String, dynamic>.from(raw);
    }

    final dynamic rawFeatures =
        data['feature_explanations'] ?? data['features'];

    if (rawFeatures is List) {
      final Map<String, dynamic> result = {};

      for (final item in rawFeatures) {
        if (item is Map) {
          final String name =
              item['feature']?.toString() ??
              item['name']?.toString() ??
              '';

          if (name.isEmpty) continue;

          if (item.containsKey('input_value')) {
            result[name] = item['input_value'];
          } else if (item.containsKey('value')) {
            result[name] = item['value'];
          }
        }
      }

      return result;
    }

    return <String, dynamic>{};
  }

  String _xaiFeatureReason(
    String feature,
    double shap,
  ) {
    final String f = feature.toLowerCase();

    if (f.contains('heart') || f == 'hr') {
      return shap >= 0
          ? 'Heart rate contributed to a higher predicted stress score. '
            'An elevated heart rate can occur with exercise, stress, '
            'dehydration, illness, or other factors.'
          : 'Heart rate contributed to a lower predicted stress score.';
    }

    if (f.contains('systolic')) {
      return shap >= 0
          ? 'Higher systolic blood pressure contributed to the model prediction.'
          : 'Systolic blood pressure reduced the model prediction.';
    }

    if (f.contains('diastolic')) {
      return shap >= 0
          ? 'Higher diastolic blood pressure contributed to the model prediction.'
          : 'Diastolic blood pressure reduced the model prediction.';
    }

    if (f.contains('activity') || f.contains('step')) {
      return shap >= 0
          ? 'Activity level contributed to a higher predicted stress score '
            'according to the trained model.'
          : 'Activity level contributed to a lower predicted stress score '
            'according to the trained model.';
    }

    if (f.contains('calor')) {
      return shap >= 0
          ? 'Calories contributed to a higher predicted stress score '
            'according to the trained model.'
          : 'Calories contributed to a lower predicted stress score '
            'according to the trained model.';
    }

    if (f.contains('spo2') || f.contains('oxygen')) {
      return shap >= 0
          ? 'Blood oxygen contributed to a higher model score and should '
            'be interpreted together with the other health measurements.'
          : 'Blood oxygen contributed to a lower model score.';
    }

    if (f.contains('hrv')) {
      return shap >= 0
          ? 'HRV contributed to a higher predicted stress score according '
            'to the trained model.'
          : 'HRV contributed to a lower predicted stress score according '
            'to the trained model.';
    }

    if (f.contains('sleep')) {
      return shap >= 0
          ? 'Sleep-related data contributed to a higher predicted stress '
            'score according to the trained model.'
          : 'Sleep-related data contributed to a lower predicted stress '
            'score according to the trained model.';
    }

    return shap >= 0
        ? 'This feature contributed positively to the current AI prediction.'
        : 'This feature contributed negatively to the current AI prediction.';
  }

  Widget _buildXAIExplanationCard() {
    final Map<String, dynamic>? data = _xaiData;

    final double? stress =
        _toDouble(data?['predicted_stress'] ??
            data?['predictedStress'] ??
            data?['stress_score']);

    final String stressLevel =
        data?['stress_level']?.toString() ??
        data?['stressLevel']?.toString() ??
        'Unknown';

    final String model =
        data?['model']?.toString() ?? 'XGBoost';

    final String method =
        data?['explanation_method']?.toString() ??
        data?['explanationMethod']?.toString() ??
        'SHAP';

    final Map<String, dynamic> shapValues =
        data == null ? <String, dynamic>{} : _xaiShapValues(data);

    final Map<String, dynamic> featureValues =
        data == null ? <String, dynamic>{} : _xaiFeatureValues(data);

    final List<MapEntry<String, dynamic>> entries =
        shapValues.entries.toList();

    entries.sort((a, b) {
      final double aValue = (_toDouble(a.value) ?? 0).abs();
      final double bValue = (_toDouble(b.value) ?? 0).abs();
      return bValue.compareTo(aValue);
    });

    return Container(
      margin: const EdgeInsets.only(bottom: 24),
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF172554), Color(0xFF111827)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(
          color: Colors.cyanAccent.withValues(alpha: 0.24),
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.cyanAccent.withValues(alpha: 0.08),
            blurRadius: 14,
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.psychology,
                color: Colors.cyanAccent,
                size: 27,
              ),
              const SizedBox(width: 10),
              const Expanded(
                child: Text(
                  'EXPLAINABLE AI',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    letterSpacing: 1.0,
                  ),
                ),
              ),
              IconButton(
                tooltip: 'Refresh XAI',
                onPressed: _startXAIListener,
                icon: const Icon(
                  Icons.refresh,
                  color: Colors.cyanAccent,
                ),
              ),
            ],
          ),

          const SizedBox(height: 4),

          const Text(
            'Why did the AI make this prediction?',
            style: TextStyle(
              color: Colors.white54,
              fontSize: 11,
            ),
          ),

          const SizedBox(height: 16),

          if (data == null)
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.04),
                borderRadius: BorderRadius.circular(14),
              ),
              child: const Row(
                children: [
                  Icon(Icons.hourglass_empty, color: Colors.white54),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Waiting for Explainable AI analysis...',
                      style: TextStyle(
                        color: Colors.white70,
                        fontSize: 12,
                      ),
                    ),
                  ),
                ],
              ),
            )
          else ...[
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: _stressLevelColor(stressLevel)
                    .withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: _stressLevelColor(stressLevel)
                      .withValues(alpha: 0.18),
                ),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.psychology,
                    color: Colors.purpleAccent,
                    size: 28,
                  ),
                  const SizedBox(width: 10),
                  const Expanded(
                    child: Text(
                      'Predicted Stress',
                      style: TextStyle(
                        color: Colors.white70,
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  Text(
                    stress != null
                        ? '${stress.toStringAsFixed(2)} — '
                          '${stressLevel.toUpperCase()}'
                        : stressLevel.toUpperCase(),
                    style: TextStyle(
                      color: _stressLevelColor(stressLevel),
                      fontSize: 13,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 12),

            Row(
              children: [
                Expanded(
                  child: _buildXAIInfoChip(
                    'MODEL',
                    model,
                    Icons.memory,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _buildXAIInfoChip(
                    'METHOD',
                    method,
                    Icons.analytics_outlined,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 18),

            const Text(
              'TOP CONTRIBUTING FACTORS',
              style: TextStyle(
                color: Colors.white,
                fontSize: 14,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 10),

            if (entries.isEmpty)
              const Text(
                'No SHAP feature values were saved in explainable_ai/latest.',
                style: TextStyle(
                  color: Colors.white54,
                  fontSize: 12,
                ),
              )
            else
              ...entries.take(5).map((entry) {
                final double shap = _toDouble(entry.value) ?? 0;
                final dynamic featureValue =
                    featureValues[entry.key] ??
                    featureValues[_normaliseFeatureKey(entry.key)];

                return _buildXAIReasonRow(
                  featureName: _formatFeatureName(entry.key),
                  value: featureValue,
                  shap: shap,
                  reason: _xaiFeatureReason(entry.key, shap),
                );
              }),

            const SizedBox(height: 14),

            Container(
              padding: const EdgeInsets.all(11),
              decoration: BoxDecoration(
                color: Colors.white.withValues(alpha: 0.035),
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Text(
                'SHAP explains how each input contributed to this model '
                'prediction. A contribution does not prove that the '
                'feature caused a disease or event.',
                style: TextStyle(
                  color: Colors.white38,
                  fontSize: 10,
                  height: 1.35,
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildXAIInfoChip(
    String title,
    String value,
    IconData icon,
  ) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.04),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Icon(icon, color: Colors.cyanAccent, size: 17),
          const SizedBox(width: 7),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    color: Colors.white38,
                    fontSize: 8,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  value,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: Colors.white70,
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildXAIReasonRow({
    required String featureName,
    required dynamic value,
    required double shap,
    required String reason,
  }) {
    final bool positive = shap >= 0;
    final Color contributionColor =
        positive ? Colors.orangeAccent : Colors.greenAccent;

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.04),
        borderRadius: BorderRadius.circular(13),
        border: Border.all(
          color: contributionColor.withValues(alpha: 0.10),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                positive ? Icons.trending_up : Icons.trending_down,
                color: contributionColor,
                size: 20,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  featureName,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 13,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              Text(
                'SHAP ${positive ? '+' : ''}${shap.toStringAsFixed(4)}',
                style: TextStyle(
                  color: contributionColor,
                  fontSize: 10,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            'Current value: ${value ?? '--'}',
            style: const TextStyle(
              color: Colors.white54,
              fontSize: 10,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            reason,
            style: const TextStyle(
              color: Colors.white70,
              fontSize: 11,
              height: 1.35,
            ),
          ),
        ],
      ),
    );
  }

  String _normaliseFeatureKey(String key) {
    return key
        .replaceAll('_', '')
        .replaceAll('-', '')
        .replaceAll(' ', '')
        .toLowerCase();
  }

  // ============================================================
  // UI
  // ============================================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F172A),

      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        centerTitle: true,

        title: Text(
          _watchName.toUpperCase(),
          style: const TextStyle(
            color: Colors.white,
            fontWeight: FontWeight.bold,
            letterSpacing: 2.0,
          ),
        ),

        iconTheme: const IconThemeData(
          color: Colors.white,
        ),
      ),

      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16.0),

          child: Column(
            crossAxisAlignment:
                CrossAxisAlignment.stretch,

            children: [

              // ==================================================
              // CONNECTION CARD
              // ==================================================

              Container(
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [
                      Color(0xFF1E293B),
                      Color(0xFF0F172A),
                    ],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),

                  borderRadius:
                      BorderRadius.circular(20),

                  border: Border.all(
                    color: Colors.cyanAccent
                        .withValues(alpha: 0.2),
                  ),

                  boxShadow: [
                    BoxShadow(
                      color: Colors.cyanAccent
                          .withValues(alpha: 0.2),
                      blurRadius: 15,
                      offset:
                          const Offset(0, 5),
                    ),
                  ],
                ),

                padding:
                    const EdgeInsets.all(20.0),

                child: Column(
                  children: [

                    Row(
                      mainAxisAlignment:
                          MainAxisAlignment.center,

                      children: [

                        Icon(
                          _connectionState ==
                                  'Connected'
                              ? Icons
                                  .bluetooth_connected
                              : Icons
                                  .bluetooth_disabled,

                          color:
                              _connectionState ==
                                      'Connected'
                                  ? Colors.cyanAccent
                                  : Colors.redAccent,

                          size: 28,
                        ),

                        const SizedBox(width: 10),

                        Text(
                          _connectionState
                              .toUpperCase(),

                          style: TextStyle(
                            color:
                                _connectionState ==
                                        'Connected'
                                    ? Colors
                                        .cyanAccent
                                    : Colors
                                        .redAccent,

                            fontSize: 20,

                            fontWeight:
                                FontWeight.w900,

                            letterSpacing: 1.5,
                          ),
                        ),
                      ],
                    ),

                    const SizedBox(height: 10),

                    Text(
                      'ID: ${widget.device.remoteId}',

                      style: TextStyle(
                        color: Colors.white
                            .withValues(alpha: 0.2),

                        fontSize: 12,

                        letterSpacing: 1.2,
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 24),

              // ==================================================
              // HEALTH METRICS
              // ==================================================

              GridView.count(
                crossAxisCount: 2,

                crossAxisSpacing: 16.0,
                mainAxisSpacing: 16.0,

                shrinkWrap: true,

                physics:
                    const NeverScrollableScrollPhysics(),

                children: [

                  // HEART RATE
                  _buildMetricCard(
                    title: 'Heart Rate',

                    value: _heartRate > 0
                        ? '$_heartRate'
                        : '--',

                    unit: 'BPM',

                    icon:
                        Icons.monitor_heart,

                    color:
                        Colors.pinkAccent,

                    isActive:
                        _heartRate > 0,
                  ),

                  // STEPS
                  _buildMetricCard(
                    title: 'Steps',

                    value: _liveSteps != null
                        ? '$_liveSteps'
                        : '--',

                    unit: 'steps',

                    icon:
                        Icons.directions_run,

                    color:
                        Colors.greenAccent,

                    isActive:
                        _liveSteps != null,
                  ),

                  // SPO2
                  _buildMetricCard(
                    title: 'Blood Oxygen',

                    value: _liveSpo2 != null
                        ? '$_liveSpo2'
                        : '--',

                    unit: '%',

                    icon:
                        Icons.water_drop_outlined,

                    color:
                        Colors.cyanAccent,

                    isActive:
                        _liveSpo2 != null,
                  ),

                  // CALORIES
                  _buildMetricCard(
                    title: 'Calories',

                    value: _liveCalories != null
                        ? '$_liveCalories'
                        : '--',

                    unit: 'kcal',

                    icon:
                        Icons.local_fire_department,

                    color:
                        Colors.orangeAccent,

                    isActive:
                        _liveCalories != null,
                  ),

                  // STRESS
                  _buildMetricCard(
                    title: 'Stress Level',

                    value: _liveStress != null
                        ? '$_liveStress'
                        : '--',

                    unit: '/100',

                    icon:
                        Icons.psychology_alt,

                    color:
                        Colors.purpleAccent,

                    isActive:
                        _liveStress != null,
                  ),

                  // BLOOD PRESSURE
                  _buildMetricCard(
                    title: 'Blood Pressure',

                    value:
                        _liveBp ?? '--',

                    unit: 'mmHg',

                    icon:
                        Icons.speed,

                    color:
                        Colors.redAccent,

                    isActive:
                        _liveBp != null,
                  ),
                ],
              ),

              const SizedBox(height: 24),

              // ============================================================
              // HEALTH ANOMALY DETECTION
              // ============================================================

              _buildHealthAnomalyCard(),

              // ============================================================
              // HEALTH TREND ANALYSIS
              // ============================================================

              _buildHealthTrendCard(),

              // ============================================================
              // ============================================================
              // AI HEALTH INSIGHTS
              // ============================================================

              _buildAIHealthInsightsCard(),

// ============================================================
              // EXPLAINABLE AI / SHAP
              // ============================================================

              _buildXAIExplanationCard(),

              // ============================================================
              // AI STRESS ANALYSIS BUTTON
// ============================================================

Container(
  margin: const EdgeInsets.only(bottom: 24),
  width: double.infinity,

  child: ElevatedButton.icon(
    icon: const Icon(
      Icons.psychology,
      color: Colors.white,
      size: 28,
    ),

    label: const Text(
      'AI STRESS ANALYSIS',
      style: TextStyle(
        color: Colors.white,
        fontWeight: FontWeight.bold,
        fontSize: 16,
      ),
    ),

    style: ElevatedButton.styleFrom(
      backgroundColor: Colors.indigoAccent,
      padding: const EdgeInsets.symmetric(
        vertical: 18,
      ),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
      ),
    ),

    onPressed: _showAIStressAnalysis,
  ),
),

              // ==================================================
              // RAW DATA STREAM
              // ==================================================

              Padding(
                padding:
                    const EdgeInsets.only(
                  left: 8.0,
                  bottom: 8.0,
                ),

                child: Row(
                  children: [

                    const Icon(
                      Icons.terminal,

                      color:
                          Colors.greenAccent,

                      size: 20,
                    ),

                    const SizedBox(width: 8),

                    Text(
                      "Raw Data Stream (AI Decoding)",

                      style: TextStyle(
                        color: Colors.white
                            .withValues(alpha: 0.2),

                        fontWeight:
                            FontWeight.bold,

                        letterSpacing: 1.1,
                      ),
                    ),
                  ],
                ),
              ),

              Container(
                height: 140,

                decoration: BoxDecoration(
                  color: Colors.black87,

                  border: Border.all(
                    color: Colors.greenAccent
                        .withValues(alpha: 0.2),
                  ),

                  borderRadius:
                      BorderRadius.circular(12),

                  boxShadow: [
                    BoxShadow(
                      color: Colors.greenAccent
                          .withValues(alpha: 0.2),

                      blurRadius: 10,

                      spreadRadius: 2,
                    ),
                  ],
                ),

                child: ListView.builder(
                  padding:
                      const EdgeInsets.all(12),

                  itemCount:
                      _rawBleLogs.length,

                  itemBuilder:
                      (context, index) {

                    return Text(
                      _rawBleLogs[index],

                      style:
                          const TextStyle(
                        fontFamily: 'Courier',

                        fontSize: 13,

                        color:
                            Colors.greenAccent,
                      ),
                    );
                  },
                ),
              ),

              const SizedBox(height: 24),

              // ==================================================
              // SYNC BUTTON
              // ==================================================

              Container(
                decoration: BoxDecoration(
                  borderRadius:
                      BorderRadius.circular(25),

                  boxShadow: [
                    BoxShadow(
                      color: Colors.indigoAccent
                          .withValues(alpha: 0.2),

                      blurRadius: 15,

                      offset:
                          const Offset(0, 5),
                    ),
                  ],
                ),

                child:
                    ElevatedButton.icon(

                  icon: const Icon(
                    Icons.cloud_sync,

                    color: Colors.white,
                  ),

                  label: const Text(
                    "SYNC WITH FIREBASE / GOOGLE FIT",

                    style: TextStyle(
                      color: Colors.white,

                      fontWeight:
                          FontWeight.bold,

                      letterSpacing: 1.0,
                    ),
                  ),

                  style:
                      ElevatedButton.styleFrom(
                    backgroundColor:
                        Colors.indigoAccent,

                    padding:
                        const EdgeInsets.symmetric(
                      vertical: 20.0,
                    ),

                    shape:
                        RoundedRectangleBorder(
                      borderRadius:
                          BorderRadius.circular(
                        25,
                      ),
                    ),
                  ),

                  onPressed: () async {

                    ScaffoldMessenger.of(
                      context,
                    ).showSnackBar(
                      const SnackBar(
                        content: Text(
                          'Syncing Data...',
                        ),

                        behavior:
                            SnackBarBehavior
                                .floating,
                      ),
                    );

                    // Push current live data
                    _pushAllLiveDataToFirebase();

                    // Sync historical health data
                    final data =
                        await _healthSyncService
                            .syncHistoricalData(
                      widget.device.remoteId.str,
                      _watchName,
                    );

                    if (context.mounted) {

                      if (data['error'] != null) {

                        showDialog(
                          context: context,

                          builder:
                              (context) =>
                                  AlertDialog(
                            backgroundColor:
                                const Color(
                              0xFF1E293B,
                            ),

                            title:
                                const Text(
                              "Sync Failed",

                              style:
                                  TextStyle(
                                color:
                                    Colors.white,
                              ),
                            ),

                            content:
                                Text(
                              data['error'],

                              style:
                                  const TextStyle(
                                color:
                                    Colors.white70,
                              ),
                            ),

                            actions: [

                              TextButton(
                                onPressed: () =>
                                    Navigator.pop(
                                  context,
                                ),

                                child:
                                    const Text(
                                  "OK",

                                  style:
                                      TextStyle(
                                    color:
                                        Colors.cyanAccent,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        );

                      } else {

                        ScaffoldMessenger.of(
                          context,
                        ).showSnackBar(
                          SnackBar(
                            content: Text(
                              data[
                                      'successMessage'] ??
                                  'Synced Successfully!',
                            ),

                            backgroundColor:
                                Colors.greenAccent
                                    .shade700,

                            behavior:
                                SnackBarBehavior
                                    .floating,
                          ),
                        );
                      }
                    }
                  },
                ),
              ),

              const SizedBox(height: 20),
            ],
          ),
        ),
      ),
    );
  }

  // ============================================================
  // METRIC CARD
  // ============================================================

  Widget _buildMetricCard({
    required String title,
    required String value,
    required String unit,
    required IconData icon,
    required Color color,
    required bool isActive,
  }) {
    return Container(
      decoration: BoxDecoration(
        color:
            Colors.white.withValues(alpha: 0.2),

        borderRadius:
            BorderRadius.circular(20),

        border: Border.all(
          color: isActive
              ? color.withValues(alpha: 0.2)
              : Colors.white.withValues(alpha: 0.2),
        ),

        boxShadow: isActive
            ? [
                BoxShadow(
                  color:
                      color.withValues(alpha: 0.2),

                  blurRadius: 15,

                  spreadRadius: 1,
                ),
              ]
            : [],
      ),

      child: Padding(
        padding:
            const EdgeInsets.all(16.0),

        child: Column(
          mainAxisAlignment:
              MainAxisAlignment.center,

          crossAxisAlignment:
              CrossAxisAlignment.start,

          children: [

            Row(
              mainAxisAlignment:
                  MainAxisAlignment.spaceBetween,

              children: [

                Icon(
                  icon,

                  color: isActive
                      ? color
                      : Colors.white54,

                  size: 28,
                ),

                if (isActive)
                  Container(
                    width: 8,
                    height: 8,

                    decoration:
                        BoxDecoration(
                      color: color,

                      shape:
                          BoxShape.circle,

                      boxShadow: [
                        BoxShadow(
                          color: color,

                          blurRadius: 4,

                          spreadRadius: 2,
                        ),
                      ],
                    ),
                  ),
              ],
            ),

            const Spacer(),

            Row(
              crossAxisAlignment:
                  CrossAxisAlignment.baseline,

              textBaseline:
                  TextBaseline.alphabetic,

              children: [

                Text(
                  value,

                  style: TextStyle(
                    fontSize: 28,

                    fontWeight:
                        FontWeight.bold,

                    color: isActive
                        ? Colors.white
                        : Colors.white54,
                  ),
                ),

                const SizedBox(width: 4),

                Text(
                  unit,

                  style: TextStyle(
                    fontSize: 14,

                    color: Colors.white
                        .withValues(alpha: 0.2),
                  ),
                ),
              ],
            ),

            const SizedBox(height: 4),

            Text(
              title,

              style: TextStyle(
                fontWeight:
                    FontWeight.w600,

                fontSize: 12,

                color: Colors.white
                    .withValues(alpha: 0.2),

                letterSpacing: 1.0,
              ),
            ),
          ],
        ),
      ),
    );
  }
}


