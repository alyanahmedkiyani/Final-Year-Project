// Test\mobile_app\lib\services\api_service.dart
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../config/api_config.dart';
import '../models/soil_result.dart';

class ApiService {
  static const String _tokenKey = 'soil_jwt_token';
  static const String _userKey = 'soil_username';

  /// Save authentication details
  static Future<void> saveToken(String token, String username) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
    await prefs.setString(_userKey, username);
  }

  /// Get stored JWT token
  static Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  /// Get stored username
  static Future<String?> getUsername() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_userKey);
  }

  /// Clear stored auth state
  static Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
  }

  /// Login user
  static Future<Map<String, dynamic>> login(
    String username,
    String password,
  ) async {
    try {
      final response = await http.post(
        Uri.parse(ApiConfig.loginUrl),
        headers: {
          'Content-Type': 'application/json',
        },
        body: jsonEncode({
          'username': username,
          'password': password,
        }),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final token = data['access_token'];

        await saveToken(token, username);

        return {
          'success': true,
          'token': token,
        };
      } else {
        final errorData = jsonDecode(response.body);

        return {
          'success': false,
          'error': errorData['detail'] ?? 'Login failed',
        };
      }
    } catch (e) {
      return {
        'success': false,
        'error':
            'Cannot connect to backend server. Ensure FastAPI is running at ${ApiConfig.baseUrl}',
      };
    }
  }

  /// Signup new user
  static Future<Map<String, dynamic>> signup(
    String username,
    String email,
    String password,
  ) async {
    try {
      final response = await http.post(
        Uri.parse(ApiConfig.signupUrl),
        headers: {
          'Content-Type': 'application/json',
        },
        body: jsonEncode({
          'username': username,
          'email': email,
          'password': password,
        }),
      );

      if (response.statusCode == 200 || response.statusCode == 201) {
        return {
          'success': true,
        };
      } else {
        final errorData = jsonDecode(response.body);

        return {
          'success': false,
          'error': errorData['detail'] ?? 'Registration failed',
        };
      }
    } catch (e) {
      return {
        'success': false,
        'error': 'Connection error: ${e.toString()}',
      };
    }
  }

  /// Estimate SOM from uploaded image file
  static Future<SoilResult> estimateSom(File imageFile) async {
    final token = await getToken();

    if (token == null) {
      return SoilResult(
        somPercentage: 0,
        confidenceScore: 0,
        status: 'Error',
        recommendation: '',
        healthScore: 0,
        soilType: '',
        isRealAi: false,
        error: 'Unauthorized',
        message: 'Please log in to analyze soil samples.',
      );
    }

    try {
      final request = http.MultipartRequest(
        'POST',
        Uri.parse(ApiConfig.estimateUrl),
      );

      request.headers['Authorization'] = 'Bearer $token';

      final String fileName = imageFile.path.split(RegExp(r'[/\\]')).last;
      final String extension = fileName.contains('.')
          ? fileName.split('.').last.toLowerCase()
          : '';

      MediaType mediaType;
      switch (extension) {
        case 'png':
          mediaType = MediaType('image', 'png');
          break;
        case 'webp':
          mediaType = MediaType('image', 'webp');
          break;
        case 'bmp':
          mediaType = MediaType('image', 'bmp');
          break;
        case 'jpg':
        case 'jpeg':
        default:
          mediaType = MediaType('image', 'jpeg');
          break;
      }

      final multipartFile = await http.MultipartFile.fromPath(
        'image',
        imageFile.path,
        filename: fileName.isNotEmpty ? fileName : 'soil_sample.jpg',
        contentType: mediaType,
      );

      request.files.add(multipartFile);

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200) {
        final jsonResponse = jsonDecode(response.body);
        return SoilResult.fromJson(jsonResponse);
      } else if (response.statusCode == 401) {
        await logout();

        return SoilResult(
          somPercentage: 0,
          confidenceScore: 0,
          status: 'Error',
          recommendation: '',
          healthScore: 0,
          soilType: '',
          isRealAi: false,
          error: 'Session Expired',
          message: 'Your session has expired. Please log in again.',
        );
      } else {
        final errorJson = jsonDecode(response.body);

        return SoilResult(
          somPercentage: 0,
          confidenceScore: 0,
          status: 'Error',
          recommendation: '',
          healthScore: 0,
          soilType: '',
          isRealAi: false,
          error: 'Analysis Error',
          message: errorJson['detail'] ?? 'Failed to analyze soil image.',
        );
      }
    } catch (e) {
      return SoilResult(
        somPercentage: 0,
        confidenceScore: 0,
        status: 'Error',
        recommendation: '',
        healthScore: 0,
        soilType: '',
        isRealAi: false,
        error: 'Network Error',
        message:
            'Could not connect to backend server at ${ApiConfig.baseUrl}. Make sure the server is running.',
      );
    }
  }
}

