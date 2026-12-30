import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final String message;
  final int statusCode;
  ApiException(this.message, this.statusCode);
  @override
  String toString() => message;
}

class GapFinderApi {
  final String baseUrl;

  GapFinderApi({String? baseUrl}) : baseUrl = baseUrl ?? _detectBaseUrl();

  static String _detectBaseUrl() {
    const envUrl = String.fromEnvironment('API_URL', defaultValue: '');
    if (envUrl.isNotEmpty) return envUrl;
    if (kIsWeb) {
      final origin = Uri.base.origin;
      // When served by FastAPI on port 8000 (or any non-dev origin), use same origin.
      if (origin.contains(':8000') || (!origin.contains('localhost') && !origin.contains('127.0.0.1'))) {
        return origin;
      }
      return 'http://127.0.0.1:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  Uri _uri(String path, [Map<String, String>? query]) {
    return Uri.parse('$baseUrl$path').replace(queryParameters: query);
  }

  Future<dynamic> _get(String path, [Map<String, String>? query]) async {
    final resp = await http.get(_uri(path, query));
    return _handle(resp);
  }

  Future<dynamic> _post(String path, [Map<String, dynamic>? body]) async {
    final resp = await http.post(
      _uri(path),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(body ?? {}),
    );
    return _handle(resp);
  }

  Future<dynamic> _put(String path, Map<String, dynamic> body) async {
    final resp = await http.put(
      _uri(path),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(body),
    );
    return _handle(resp);
  }

  dynamic _handle(http.Response resp) {
    final text = utf8.decode(resp.bodyBytes);
    final decoded = text.isNotEmpty ? jsonDecode(text) : {};
    if (resp.statusCode >= 400) {
      final detail = decoded is Map ? (decoded['detail']?.toString() ?? 'Request failed') : 'Request failed';
      throw ApiException(detail, resp.statusCode);
    }
    return decoded;
  }

  // Status & Auth
  Future<Map<String, dynamic>> getStatus() async => Map<String, dynamic>.from(await _get('/api/status'));
  Future<List<Map<String, dynamic>>> getSampleAccounts() async =>
      List<Map<String, dynamic>>.from(await _get('/api/sample-accounts'));
  Future<Map<String, dynamic>> getWalkthrough() async => Map<String, dynamic>.from(await _get('/api/walkthrough'));

  Future<Map<String, dynamic>> studentLogin(String handle, String pin) async =>
      Map<String, dynamic>.from(await _post('/api/auth/student', {'handle': handle, 'pin': pin}));

  Future<Map<String, dynamic>> instructorLogin(String username, String password) async =>
      Map<String, dynamic>.from(await _post('/api/auth/instructor', {'username': username, 'password': password}));

  // Student
  Future<Map<String, dynamic>> getStudentDashboard(String sid) async =>
      Map<String, dynamic>.from(await _get('/api/student/$sid/dashboard'));

  Future<void> setLanguage(String sid, String lang) async =>
      _post('/api/student/$sid/language', {'lang': lang});

  Future<Map<String, dynamic>> getLesson(String concept, String lang, String strategy) async =>
      Map<String, dynamic>.from(await _get('/api/lesson/$concept', {'lang': lang, 'strategy': strategy}));

  Future<Map<String, dynamic>> runCycle(String sid, String concept, String lang, bool offline) async =>
      Map<String, dynamic>.from(
        await _post('/api/student/$sid/cycle', {'concept': concept, 'lang': lang, 'offline': offline}),
      );

  Future<Map<String, dynamic>> startQuiz(String sid, String concept, String mode) async =>
      Map<String, dynamic>.from(await _post('/api/student/$sid/quiz/start', {'concept': concept, 'mode': mode}));

  Future<Map<String, dynamic>> submitQuiz({
    required String sid,
    required String concept,
    required String mode,
    required List<String> questionIds,
    required Map<String, String> answers,
    required String lang,
    required bool offline,
  }) async =>
      Map<String, dynamic>.from(
        await _post('/api/student/$sid/quiz/submit', {
          'concept': concept,
          'mode': mode,
          'question_ids': questionIds,
          'answers': answers,
          'lang': lang,
          'offline': offline,
        }),
      );

  Future<List<Map<String, dynamic>>> getModules(String lang) async {
    final data = await _get('/api/modules', {'lang': lang});
    return List<Map<String, dynamic>>.from(data['modules']);
  }

  Future<void> completeModule(String sid, String moduleId) async =>
      _post('/api/student/$sid/modules/complete', {'module_id': moduleId});

  Future<List<Map<String, dynamic>>> searchDocs(String q) async =>
      List<Map<String, dynamic>>.from(await _get('/api/docs/search', {'q': q}));

  Future<void> joinQueue(String sid) async => _post('/api/queue/join', {'student_id': sid});
  Future<void> endTurn(String sid) async => _post('/api/queue/end', {'student_id': sid});

  // Instructor
  Future<Map<String, dynamic>> getInstructorSummary() async =>
      Map<String, dynamic>.from(await _get('/api/instructor/summary'));

  Future<void> resolveFlag(int flagId) async => _post('/api/instructor/flags/$flagId/resolve');

  Future<Map<String, String>> getAttendanceForDate(String day) async {
    final data = await _get('/api/instructor/attendance', {'day': day});
    return Map<String, String>.from(data['statuses']);
  }

  Future<int> saveBulkAttendance(String day, List<Map<String, String>> entries) async {
    final data = await _post('/api/instructor/attendance/bulk', {'day': day, 'entries': entries});
    return data['saved'] as int;
  }

  Future<void> addStudent({
    required String nickname,
    required String department,
    required String lang,
    required String pin,
    required bool peerMentor,
  }) async =>
      _post('/api/instructor/students', {
        'nickname': nickname,
        'department': department,
        'lang': lang,
        'pin': pin,
        'peer_mentor': peerMentor,
      });

  Future<Map<String, dynamic>> inspectStudent(String sid) async =>
      Map<String, dynamic>.from(await _get('/api/instructor/students/$sid'));

  Future<void> unlockRetry(String sid, String concept) async =>
      _post('/api/instructor/students/$sid/unlock/$concept');

  Future<List<Map<String, dynamic>>> getMessages() async =>
      List<Map<String, dynamic>>.from(await _get('/api/instructor/messages'));

  Future<void> createMessage(String sid, String concept, String lang, String note) async =>
      _post('/api/instructor/messages', {'student_id': sid, 'concept': concept, 'lang': lang, 'note': note});

  Future<void> updateMessage(int id, String subject, String body) async =>
      _put('/api/instructor/messages/$id', {'subject': subject, 'body': body});

  Future<void> approveMessage(int id) async => _post('/api/instructor/messages/$id/approve');

  Future<List<Map<String, dynamic>>> getTraces() async =>
      List<Map<String, dynamic>>.from(await _get('/api/instructor/traces'));

  Future<Map<String, dynamic>> checkModel() async =>
      Map<String, dynamic>.from(await _post('/api/instructor/system/check-model'));

  Future<Map<String, dynamic>> checkRule() async =>
      Map<String, dynamic>.from(await _post('/api/instructor/system/check-rule'));

  String materialUrl(String path) => '$baseUrl$path';
}
