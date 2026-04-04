import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'dart:io';
import '../services/api_service.dart';
import 'home_screen.dart';
import 'face_register_screen.dart';

class FaceScanScreen extends StatefulWidget {
  const FaceScanScreen({super.key});

  @override
  State<FaceScanScreen> createState() => _FaceScanScreenState();
}

class _FaceScanScreenState extends State<FaceScanScreen> {
  bool _isScanning = false;
  String _message = 'Look at the camera to login';
  String _errorMessage = '';
  final ImagePicker _picker = ImagePicker();

  @override
  void initState() {
    super.initState();
    Future.delayed(const Duration(seconds: 1), _scanFace);
  }

  Future<void> _scanFace() async {
    setState(() {
      _isScanning = true;
      _message = 'Scanning face...';
      _errorMessage = '';
    });

    try {
      final photo = await _picker.pickImage(
        source: ImageSource.camera,
        preferredCameraDevice: CameraDevice.front,
        imageQuality: 100,
      );

      if (photo == null) {
        setState(() {
          _isScanning = false;
          _message = 'Look at the camera to login';
        });
        return;
      }

      final result = await ApiService.faceLogin(File(photo.path));
      final statusCode = result['status_code'] ?? 0;

      if (statusCode == 200 && result.containsKey('access_token')) {
        // ─── Known user → go home ──────────────────
        await ApiService.saveToken(result['access_token']);
        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('username', result['username']);

        if (mounted) {
          Navigator.pushReplacement(
            context,
            MaterialPageRoute(builder: (_) => const HomeScreen()),
          );
        }
      } else if (statusCode == 404) {
        // ─── Unknown face → go to register ────────
        if (mounted) {
          Navigator.pushReplacement(
            context,
            MaterialPageRoute(builder: (_) => const FaceRegisterScreen()),
          );
        }
      } else if (statusCode == 400) {
        // ─── No face detected ──────────────────────
        setState(() {
          _isScanning = false;
          _errorMessage = 'No face detected. Try again.';
          _message = 'Look at the camera clearly';
        });
      } else {
        setState(() {
          _isScanning = false;
          _errorMessage = result['detail'] ?? 'Something went wrong';
          _message = 'Try again';
        });
      }
    } catch (e) {
      setState(() {
        _isScanning = false;
        _errorMessage = 'Cannot connect to server';
        _message = 'Try again';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.green[50],
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Container(
                padding: const EdgeInsets.all(24),
                decoration: const BoxDecoration(
                  color: Colors.green,
                  shape: BoxShape.circle,
                ),
                child: Icon(
                  _isScanning ? Icons.face_retouching_natural : Icons.face,
                  size: 80,
                  color: Colors.white,
                ),
              ),
              const SizedBox(height: 24),
              Text(
                _message,
                style: const TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                ),
                textAlign: TextAlign.center,
              ),
              if (_isScanning) ...[
                const SizedBox(height: 16),
                const CircularProgressIndicator(color: Colors.green),
              ],
              if (_errorMessage.isNotEmpty) ...[
                const SizedBox(height: 12),
                Text(
                  _errorMessage,
                  style: const TextStyle(color: Colors.red),
                  textAlign: TextAlign.center,
                ),
              ],
              const SizedBox(height: 32),
              if (!_isScanning)
                SizedBox(
                  width: double.infinity,
                  height: 50,
                  child: ElevatedButton.icon(
                    onPressed: _scanFace,
                    icon: const Icon(Icons.camera_alt, color: Colors.white),
                    label: const Text(
                      'Scan Again',
                      style: TextStyle(fontSize: 18, color: Colors.white),
                    ),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.green,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
