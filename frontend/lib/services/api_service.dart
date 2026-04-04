import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../constants.dart';

class ApiService {
  // ─── Save token locally on phone ──────────────────────
  static Future<void> saveToken(String token) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('token', token);
  }

  // ─── Get saved token ──────────────────────────────────
  static Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString('token');
  }

  // ─── Clear token on logout ────────────────────────────
  static Future<void> clearToken() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('token');
  }

  // ─── Register ─────────────────────────────────────────
  static Future<Map<String, dynamic>> register(
    String username,
    String password,
  ) async {
    final response = await http.post(
      Uri.parse('${Constants.baseUrl}/auth/register'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username, 'password': password}),
    );
    return jsonDecode(response.body);
  }

  // ─── Login ────────────────────────────────────────────
  static Future<Map<String, dynamic>> login(
    String username,
    String password,
  ) async {
    final response = await http.post(
      Uri.parse('${Constants.baseUrl}/auth/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username, 'password': password}),
    );
    return jsonDecode(response.body);
  }

  // ─── Detect Waste ─────────────────────────────────────
  static Future<Map<String, dynamic>> detectWaste(File imageFile) async {
    final token = await getToken();
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('${Constants.baseUrl}/detect/'),
    );
    request.headers['Authorization'] = 'Bearer $token';
    request.files.add(
      await http.MultipartFile.fromPath('file', imageFile.path),
    );
    final response = await request.send();
    final body = await response.stream.bytesToString();
    return jsonDecode(body);
  }

  // ─── Get Points ───────────────────────────────────────
  static Future<Map<String, dynamic>> getPoints() async {
    final token = await getToken();
    final response = await http.get(
      Uri.parse('${Constants.baseUrl}/users/points'),
      headers: {'Authorization': 'Bearer $token'},
    );
    return jsonDecode(response.body);
  }

  // ─── Get History ──────────────────────────────────────
  static Future<Map<String, dynamic>> getHistory() async {
    final token = await getToken();
    final response = await http.get(
      Uri.parse('${Constants.baseUrl}/users/history'),
      headers: {'Authorization': 'Bearer $token'},
    );
    return jsonDecode(response.body);
  }

  // ─── Register With Face Only ───────────────────────────
  static Future<Map<String, dynamic>> registerFace(
    String firstName,
    String lastName,
    String phone,
    File imageFile,
  ) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse(
        '${Constants.baseUrl}/face/register-face'
        '?first_name=$firstName'
        '&last_name=$lastName'
        '&phone=$phone',
      ),
    );
    request.files.add(
      await http.MultipartFile.fromPath('file', imageFile.path),
    );
    final response = await request.send();
    final body = await response.stream.bytesToString();
    return jsonDecode(body);
  }

  // ─── Face Login ────────────────────────────────────────
  static Future<Map<String, dynamic>> faceLogin(File imageFile) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('${Constants.baseUrl}/face/face-login'),
    );
    request.files.add(
      await http.MultipartFile.fromPath('file', imageFile.path),
    );
    final response = await request.send();
    final body = await response.stream.bytesToString();
    final data = jsonDecode(body);

    // ─── Critical: add status code to response ─────────
    data['status_code'] = response.statusCode;
    return data;
  }
}
