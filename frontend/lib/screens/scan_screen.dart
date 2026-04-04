import 'package:flutter/material.dart';
import 'package:frontend/services/inactivity_timer.dart';
import 'package:image_picker/image_picker.dart';
import 'dart:io';
import '../services/api_service.dart';

class ScanScreen extends StatefulWidget {
  const ScanScreen({super.key});

  @override
  State<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends State<ScanScreen>with InactivityTimer {
  File? _selectedImage;
  bool _isLoading = false;
  Map<String, dynamic>? _result;
  String _errorMessage = '';

  final ImagePicker _picker = ImagePicker();
  @override
  void initState() {
    super.initState();
    startInactivityTimer();
  }

  @override
  void dispose() {
    cancelInactivityTimer(); // ← add this
    super.dispose();
  }
  // ─── Pick image from camera ────────────────────────────
  Future<void> _takePhoto() async {
    final photo = await _picker.pickImage(
      source: ImageSource.camera,
      imageQuality: 85,
    );
    if (photo != null) {
      setState(() {
        _selectedImage = File(photo.path);
        _result = null;
        _errorMessage = '';
      });
    }
  }

  // ─── Pick image from gallery ───────────────────────────
  Future<void> _pickFromGallery() async {
    final photo = await _picker.pickImage(
      source: ImageSource.gallery,
      imageQuality: 85,
    );
    if (photo != null) {
      setState(() {
        _selectedImage = File(photo.path);
        _result = null;
        _errorMessage = '';
      });
    }
  }

  // ─── Send image to FastAPI ─────────────────────────────
  Future<void> _detectWaste() async {
    if (_selectedImage == null) return;

    setState(() {
      _isLoading = true;
      _errorMessage = '';
    });

    try {
      final result = await ApiService.detectWaste(_selectedImage!);

      if (result.containsKey('waste_type')) {
        setState(() {
          _result = result;
        });
      } else {
        setState(() {
          _errorMessage = result['detail'] ?? 'Detection failed';
        });
      }
    } catch (e) {
      setState(() {
        _errorMessage = 'Cannot connect to server.';
      });
    }

    setState(() => _isLoading = false);
  }

  // ─── Get color based on waste type ────────────────────
  Color _getWasteColor(String wasteType) {
    switch (wasteType) {
      case 'plastic':
        return Colors.blue;
      case 'metal':
        return Colors.grey;
      case 'glass':
        return Colors.cyan;
      case 'paper':
        return Colors.orange;
      case 'cardboard':
        return Colors.brown;
      default:
        return Colors.green;
    }
  }

  // ─── Get icon based on waste type ─────────────────────
  IconData _getWasteIcon(String wasteType) {
    switch (wasteType) {
      case 'plastic':
        return Icons.local_drink;
      case 'metal':
        return Icons.hardware;
      case 'glass':
        return Icons.wine_bar;
      case 'paper':
        return Icons.description;
      case 'cardboard':
        return Icons.inventory_2;
      default:
        return Icons.delete;
    }
  }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: resetInactivityTimer,
      onPanDown: (_)=> resetInactivityTimer(),
      child: Scaffold(
        backgroundColor: Colors.green[50],
        appBar: AppBar(
          backgroundColor: Colors.green,
          title: const Text('Scan Waste', style: TextStyle(color: Colors.white)),
          iconTheme: const IconThemeData(color: Colors.white),
        ),
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              // ─── Image Preview ───────────────────────
              Container(
                width: double.infinity,
                height: 250,
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: Colors.green, width: 2),
                ),
                child: _selectedImage != null
                    ? ClipRRect(
                        borderRadius: BorderRadius.circular(14),
                        child: Image.file(_selectedImage!, fit: BoxFit.cover),
                      )
                    : const Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(Icons.camera_alt, size: 60, color: Colors.green),
                          SizedBox(height: 8),
                          Text(
                            'Take a photo of waste',
                            style: TextStyle(color: Colors.grey),
                          ),
                        ],
                      ),
              ),
              const SizedBox(height: 20),
      
              // ─── Camera and Gallery Buttons ──────────
              Row(
                children: [
                  Expanded(
                    child: ElevatedButton.icon(
                      onPressed: _takePhoto,
                      icon: const Icon(Icons.camera_alt, color: Colors.white),
                      label: const Text(
                        'Camera',
                        style: TextStyle(color: Colors.white),
                      ),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.green,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: _pickFromGallery,
                      icon: const Icon(Icons.photo_library, color: Colors.green),
                      label: const Text(
                        'Gallery',
                        style: TextStyle(color: Colors.green),
                      ),
                      style: OutlinedButton.styleFrom(
                        side: const BorderSide(color: Colors.green),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
      
              // ─── Detect Button ───────────────────────
              if (_selectedImage != null && _result == null)
                SizedBox(
                  width: double.infinity,
                  height: 55,
                  child: ElevatedButton(
                    onPressed: _isLoading ? null : _detectWaste,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.green[700],
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    child: _isLoading
                        ? const CircularProgressIndicator(color: Colors.white)
                        : const Text(
                            '🔍 Detect Waste',
                            style: TextStyle(fontSize: 18, color: Colors.white),
                          ),
                  ),
                ),
      
              // ─── Error Message ───────────────────────
              if (_errorMessage.isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 12),
                  child: Text(
                    _errorMessage,
                    style: const TextStyle(color: Colors.red),
                  ),
                ),
      
              // ─── Result Card ─────────────────────────
              if (_result != null) ...[
                const SizedBox(height: 24),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(24),
                  decoration: BoxDecoration(
                    color: _getWasteColor(_result!['waste_type']),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Column(
                    children: [
                      Icon(
                        _getWasteIcon(_result!['waste_type']),
                        size: 60,
                        color: Colors.white,
                      ),
                      const SizedBox(height: 8),
                      Text(
                        _result!['waste_type'].toString().toUpperCase(),
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 28,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Confidence: ${_result!['confidence']}',
                        style: const TextStyle(
                          color: Colors.white70,
                          fontSize: 14,
                        ),
                      ),
                      const Divider(color: Colors.white30, height: 24),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceAround,
                        children: [
                          Column(
                            children: [
                              const Text(
                                'Points Earned',
                                style: TextStyle(
                                  color: Colors.white70,
                                  fontSize: 12,
                                ),
                              ),
                              Text(
                                '+${_result!['points_earned']}',
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 32,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                          Column(
                            children: [
                              const Text(
                                'Total Points',
                                style: TextStyle(
                                  color: Colors.white70,
                                  fontSize: 12,
                                ),
                              ),
                              Text(
                                '${_result!['total_points']}',
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 32,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
