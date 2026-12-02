// lib/config/api_config.dart
import 'dart:io';
import 'package:flutter/foundation.dart';

class ApiConfig {
  // Replace this with your laptop's IPv4 address
  static const String physicalDeviceIp = '172.21.19.98';
  static const int port = 8000;

  static String get baseUrl {
    if (kIsWeb) {
      return 'http://localhost:$port';
    } else if (Platform.isAndroid || Platform.isIOS) {
      // Physical Android/iOS device
      return 'http://$physicalDeviceIp:$port';
    }

    // Fallback
    return 'http://$physicalDeviceIp:$port';
  }

  // API Endpoints
  static String get loginUrl => '$baseUrl/login';
  static String get signupUrl => '$baseUrl/signup';
  static String get estimateUrl => '$baseUrl/estimate';
}