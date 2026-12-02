// lib/models/soil_result.dart

class SoilResult {
  final String? somCategory;
  final double somPercentage;
  final double confidenceScore;
  final String status;
  final String recommendation;
  final int healthScore;
  final String soilType;
  final bool isRealAi;
  final String? error;
  final String? message;

  SoilResult({
    this.somCategory,
    required this.somPercentage,
    required this.confidenceScore,
    required this.status,
    required this.recommendation,
    required this.healthScore,
    required this.soilType,
    required this.isRealAi,
    this.error,
    this.message,
  });

  factory SoilResult.fromJson(Map<String, dynamic> json) {
    if (json.containsKey('error') && json['error'] != null) {
      return SoilResult(
        somPercentage: 0,
        confidenceScore: 0,
        status: 'Error',
        recommendation: '',
        healthScore: 0,
        soilType: '',
        isRealAi: false,
        error: json['error']?.toString(),
        message: json['message']?.toString() ?? 'No soil detected. Please capture or upload a clear image of soil only.',
      );
    }

    return SoilResult(
      somCategory: json['som_category']?.toString() ?? 'Medium',
      somPercentage: (json['som_percentage'] as num?)?.toDouble() ?? 0.0,
      confidenceScore: (json['confidence_score'] as num?)?.toDouble() ?? 0.0,
      status: json['status']?.toString() ?? '',
      recommendation: json['recommendation']?.toString() ?? '',
      healthScore: (json['health_score'] as num?)?.toInt() ?? 0,
      soilType: json['soil_type']?.toString() ?? 'Loamy',
      isRealAi: json['is_real_ai'] == true,
    );
  }

  bool get hasError => error != null && error!.isNotEmpty;
}
