import 'dart:async';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../services/api_service.dart';
import '../screens/face_scan_screen.dart';

mixin InactivityTimer<T extends StatefulWidget> on State<T> {
  Timer? _timer;
  static const int _timeoutSeconds = 14;

  // ─── Start timer ───────────────────────────────────────
  void startInactivityTimer() {
    _resetTimer();
  }

  // ─── Reset timer on any interaction ───────────────────
  void resetInactivityTimer() {
    _resetTimer();
  }

  void _resetTimer() {
    _timer?.cancel();
    _timer = Timer(
      const Duration(seconds: _timeoutSeconds),
      _handleInactivity,
    );
  }

  // ─── Logout when timer expires ─────────────────────────
  Future<void> _handleInactivity() async {
    await ApiService.clearToken();
    final prefs = await SharedPreferences.getInstance();
    await prefs.clear();

    if (mounted) {
      Navigator.pushAndRemoveUntil(
        context,
        MaterialPageRoute(builder: (_) => const FaceScanScreen()),
        (route) => false,
      );
    }
  }

  // ─── Cancel timer when leaving screen ─────────────────
  void cancelInactivityTimer() {
    _timer?.cancel();
  }
}