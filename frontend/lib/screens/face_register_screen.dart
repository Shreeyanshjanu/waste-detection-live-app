import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'dart:io';
import '../services/api_service.dart';
import 'home_screen.dart';

class FaceRegisterScreen extends StatefulWidget {
  const FaceRegisterScreen({super.key});

  @override
  State<FaceRegisterScreen> createState() => _FaceRegisterScreenState();
}

class _FaceRegisterScreenState extends State<FaceRegisterScreen> {
  bool _isLoading = false;
  File? _capturedImage;
  String _message = '';
  final ImagePicker _picker = ImagePicker();
  final _usernameController = TextEditingController();

  Future<void> _captureFace() async {
    final photo = await _picker.pickImage(
      source: ImageSource.camera,
      preferredCameraDevice: CameraDevice.front,
      imageQuality: 100,
    );
    if (photo != null) {
      setState(() {
        _capturedImage = File(photo.path);
        _message = '';
      });
    }
  }

  Future<void> _registerFace() async {
    if (_capturedImage == null) {
      setState(() => _message = 'Please take a selfie first');
      return;
    }
    if (_usernameController.text.trim().isEmpty) {
      setState(() => _message = 'Please enter a username');
      return;
    }

    setState(() {
      _isLoading = true;
      _message = '';
    });

    final result = await ApiService.registerFace(
      _usernameController.text.trim(),
      _capturedImage!,
    );

    if (result.containsKey('access_token')) {
      await ApiService.saveToken(result['access_token']);
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('username', result['username']);

      if (mounted) {
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(builder: (_) => const HomeScreen()),
        );
      }
    } else {
      setState(() {
        _message = result['detail'] ?? 'Registration failed';
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.green[50],
      appBar: AppBar(
        backgroundColor: Colors.green,
        title: const Text(
          'Create Account',
          style: TextStyle(color: Colors.white),
        ),
        automaticallyImplyLeading: false,
      ),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Text(
              'New here! Enter a username and take a selfie',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 16, color: Colors.grey),
            ),
            const SizedBox(height: 24),

            // ─── Face Preview ──────────────────────────
            Container(
              width: 160,
              height: 160,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: Colors.green, width: 3),
                color: Colors.white,
              ),
              child: _capturedImage != null
                  ? ClipOval(
                      child: Image.file(
                        _capturedImage!,
                        fit: BoxFit.cover,
                      ),
                    )
                  : const Icon(
                      Icons.face,
                      size: 60,
                      color: Colors.green,
                    ),
            ),
            const SizedBox(height: 20),

            // ─── Username Field ────────────────────────
            TextField(
              controller: _usernameController,
              decoration: InputDecoration(
                labelText: 'Choose a username',
                prefixIcon: const Icon(Icons.person),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
                filled: true,
                fillColor: Colors.white,
              ),
            ),
            const SizedBox(height: 16),

            // ─── Error Message ─────────────────────────
            if (_message.isNotEmpty)
              Text(
                _message,
                style: const TextStyle(color: Colors.red),
              ),
            const SizedBox(height: 8),

            // ─── Selfie Button ─────────────────────────
            SizedBox(
              width: double.infinity,
              height: 50,
              child: ElevatedButton.icon(
                onPressed: _captureFace,
                icon: const Icon(Icons.camera_alt, color: Colors.white),
                label: const Text(
                  'Take Selfie',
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
            const SizedBox(height: 12),

            // ─── Register Button ───────────────────────
            if (_capturedImage != null)
              SizedBox(
                width: double.infinity,
                height: 50,
                child: ElevatedButton.icon(
                  onPressed: _isLoading ? null : _registerFace,
                  icon: const Icon(Icons.check, color: Colors.white),
                  label: _isLoading
                      ? const CircularProgressIndicator(color: Colors.white)
                      : const Text(
                          'Create Account',
                          style: TextStyle(
                            fontSize: 18,
                            color: Colors.white,
                          ),
                        ),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.green[700],
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}