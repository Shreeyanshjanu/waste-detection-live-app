import 'package:flutter/material.dart';
import 'package:frontend/services/inactivity_timer.dart';
import '../services/api_service.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> with InactivityTimer{
  bool _isLoading = true;
  Map<String, dynamic>? _data;
  String _errorMessage = '';

  @override
  void initState() {
    super.initState();
    _loadHistory();
    startInactivityTimer();
  }

  @override
  void dispose() {
    cancelInactivityTimer(); // ← add this
    super.dispose();
  }

  Future<void> _loadHistory() async {
    try {
      final result = await ApiService.getHistory();
      setState(() {
        _data = result;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _errorMessage = 'Cannot load history.';
        _isLoading = false;
      });
    }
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
          title: const Text(
            'Scan History',
            style: TextStyle(color: Colors.white),
          ),
          iconTheme: const IconThemeData(color: Colors.white),
        ),
        body: _isLoading
            ? const Center(child: CircularProgressIndicator())
            : _errorMessage.isNotEmpty
            ? Center(child: Text(_errorMessage))
            : Column(
                children: [
                  // ─── Summary Card ──────────────────
                  Container(
                    width: double.infinity,
                    margin: const EdgeInsets.all(16),
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: Colors.green,
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceAround,
                      children: [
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
                              '${_data!['total_points']}',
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
                              'Total Scans',
                              style: TextStyle(
                                color: Colors.white70,
                                fontSize: 12,
                              ),
                            ),
                            Text(
                              '${_data!['total_scans']}',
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
                  ),
      
                  // ─── History List ──────────────────
                  Expanded(
                    child: _data!['history'].isEmpty
                        ? const Center(
                            child: Text(
                              'No scans yet!\nStart scanning waste ♻️',
                              textAlign: TextAlign.center,
                              style: TextStyle(fontSize: 16, color: Colors.grey),
                            ),
                          )
                        : ListView.builder(
                            padding: const EdgeInsets.symmetric(horizontal: 16),
                            itemCount: _data!['history'].length,
                            itemBuilder: (context, index) {
                              final log = _data!['history'][index];
                              final wasteType = log['waste_type'];
      
                              return Container(
                                margin: const EdgeInsets.only(bottom: 12),
                                padding: const EdgeInsets.all(16),
                                decoration: BoxDecoration(
                                  color: Colors.white,
                                  borderRadius: BorderRadius.circular(12),
                                  border: Border(
                                    left: BorderSide(
                                      color: _getWasteColor(wasteType),
                                      width: 5,
                                    ),
                                  ),
                                ),
                                child: Row(
                                  children: [
                                    // Icon
                                    Container(
                                      padding: const EdgeInsets.all(8),
                                      decoration: BoxDecoration(
                                        color: _getWasteColor(
                                          wasteType,
                                        ).withOpacity(0.1),
                                        borderRadius: BorderRadius.circular(8),
                                      ),
                                      child: Icon(
                                        _getWasteIcon(wasteType),
                                        color: _getWasteColor(wasteType),
                                      ),
                                    ),
                                    const SizedBox(width: 12),
      
                                    // Waste type and confidence
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment:
                                            CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            wasteType.toUpperCase(),
                                            style: const TextStyle(
                                              fontWeight: FontWeight.bold,
                                              fontSize: 16,
                                            ),
                                          ),
                                          Text(
                                            'Confidence: ${log['confidence']}',
                                            style: const TextStyle(
                                              color: Colors.grey,
                                              fontSize: 12,
                                            ),
                                          ),
                                          Text(
                                            log['timestamp'].toString().substring(
                                              0,
                                              19,
                                            ),
                                            style: const TextStyle(
                                              color: Colors.grey,
                                              fontSize: 11,
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
      
                                    // Points
                                    Container(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 12,
                                        vertical: 6,
                                      ),
                                      decoration: BoxDecoration(
                                        color: Colors.green,
                                        borderRadius: BorderRadius.circular(20),
                                      ),
                                      child: Text(
                                        '+${log['points_earned']}',
                                        style: const TextStyle(
                                          color: Colors.white,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              );
                            },
                          ),
                  ),
                ],
              ),
      ),
    );
  }
}
