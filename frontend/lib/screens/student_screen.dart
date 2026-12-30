import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/shared_widgets.dart';

class StudentScreen extends StatefulWidget {
  final GapFinderApi api;
  final bool offline;
  final ValueChanged<String?> onAuthChanged;

  const StudentScreen({
    super.key,
    required this.api,
    required this.offline,
    required this.onAuthChanged,
  });

  @override
  State<StudentScreen> createState() => _StudentScreenState();
}

class _StudentScreenState extends State<StudentScreen> {
  final _idCtrl = TextEditingController();
  final _pinCtrl = TextEditingController();
  final _docsCtrl = TextEditingController();
  final _sprintCtrl = TextEditingController();

  bool _loading = false;
  String? _error;
  List<Map<String, dynamic>> _sampleAccounts = [];

  Map<String, dynamic>? _student;
  Map<String, dynamic>? _dashboard;
  List<Map<String, dynamic>> _modules = [];
  List<Map<String, dynamic>> _docResults = [];

  String _lang = 'en';
  String _selectedConcept = 'variables';
  String _strategy = 'concise_example';
  int _tabIndex = 0;

  Map<String, dynamic>? _lessonData;
  Map<String, dynamic>? _traceData;
  Map<String, dynamic>? _cycleResult;

  // Quiz state
  String _quizConcept = 'variables';
  String _quizMode = 'full';
  List<Map<String, dynamic>> _quizQuestions = [];
  final Map<String, String> _answers = {};
  Map<String, dynamic>? _quizResult;

  @override
  void initState() {
    super.initState();
    _loadSampleAccounts();
  }

  @override
  void dispose() {
    _idCtrl.dispose();
    _pinCtrl.dispose();
    _docsCtrl.dispose();
    _sprintCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadSampleAccounts() async {
    try {
      final list = await widget.api.getSampleAccounts();
      if (mounted) setState(() => _sampleAccounts = list);
    } catch (_) {}
  }

  Future<void> _signIn() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await widget.api.studentLogin(_idCtrl.text.trim(), _pinCtrl.text.trim());
      final st = Map<String, dynamic>.from(res['student']);
      _student = st;
      _lang = (st['lang'] ?? 'en').toString();
      widget.onAuthChanged(st['nickname']?.toString());
      await _refreshAll();
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _signOut() async {
    final sid = _student?['id']?.toString();
    if (sid != null) {
      try {
        await widget.api.endTurn(sid);
      } catch (_) {}
    }
    setState(() {
      _student = null;
      _dashboard = null;
      _cycleResult = null;
      _quizQuestions = [];
      _quizResult = null;
      _tabIndex = 0;
    });
    widget.onAuthChanged(null);
  }

  Future<void> _refreshAll() async {
    final sid = _student?['id']?.toString();
    if (sid == null) return;
    final dash = await widget.api.getStudentDashboard(sid);
    final mods = await widget.api.getModules(_lang);
    final cur = (dash['current_concept'] ?? 'variables').toString();
    if (_dashboard == null) {
      _selectedConcept = cur;
      final priorities = List<Map<String, dynamic>>.from(dash['priorities'] ?? []);
      _quizConcept = priorities.isNotEmpty ? (priorities.first['concept'] ?? cur).toString() : cur;
    }
    final lessonRes = await widget.api.getLesson(_selectedConcept, _lang, _strategy);
    if (!mounted) return;
    setState(() {
      _dashboard = dash;
      _student = Map<String, dynamic>.from(dash['student']);
      _modules = mods;
      _lessonData = Map<String, dynamic>.from(lessonRes['lesson']);
      _traceData = Map<String, dynamic>.from(lessonRes['trace']);
    });
  }

  Future<void> _selectConcept(String concept) async {
    setState(() {
      _selectedConcept = concept;
      _loading = true;
    });
    try {
      final res = await widget.api.getLesson(concept, _lang, _strategy);
      if (mounted) {
        setState(() {
          _lessonData = Map<String, dynamic>.from(res['lesson']);
          _traceData = Map<String, dynamic>.from(res['trace']);
        });
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _changeLang(String lang) async {
    final sid = _student?['id']?.toString();
    if (sid == null || lang == _lang) return;
    setState(() {
      _lang = lang;
      _loading = true;
    });
    try {
      await widget.api.setLanguage(sid, lang);
      await _refreshAll();
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _runCycle() async {
    final sid = _student?['id']?.toString();
    if (sid == null) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final cycle = await widget.api.runCycle(sid, _selectedConcept, _lang, widget.offline);
      final lesson = Map<String, dynamic>.from(cycle['lesson']);
      final newConcept = (lesson['concept'] ?? _selectedConcept).toString();
      final dash = await widget.api.getStudentDashboard(sid);
      if (mounted) {
        setState(() {
          _cycleResult = cycle;
          _selectedConcept = newConcept;
          _lessonData = lesson;
          _traceData = Map<String, dynamic>.from(cycle['trace']);
          _dashboard = dash;
        });
      }
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _startQuiz(String mode) async {
    final sid = _student?['id']?.toString();
    if (sid == null) return;
    setState(() {
      _loading = true;
      _quizResult = null;
      _answers.clear();
      _quizMode = mode;
    });
    try {
      final res = await widget.api.startQuiz(sid, _quizConcept, mode);
      if (mounted) {
        setState(() {
          _quizQuestions = List<Map<String, dynamic>>.from(res['questions']);
        });
      }
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _submitQuiz() async {
    final sid = _student?['id']?.toString();
    if (sid == null || _quizQuestions.isEmpty) return;
    setState(() => _loading = true);
    try {
      final res = await widget.api.submitQuiz(
        sid: sid,
        concept: _quizConcept,
        mode: _quizMode,
        questionIds: _quizQuestions.map((q) => q['id'].toString()).toList(),
        answers: Map<String, String>.from(_answers),
        lang: _lang,
        offline: widget.offline,
      );
      await _refreshAll();
      if (mounted) setState(() => _quizResult = res);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_student == null || _dashboard == null) {
      return _buildLoginView();
    }
    return _buildWorkspace();
  }

  Widget _buildLoginView() {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 420),
          child: Column(
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text('Sign in', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
                      const SizedBox(height: 6),
                      const Text(
                        'Enter your student ID and passcode to continue.',
                        style: TextStyle(fontSize: 13.5, color: AppColors.textMuted),
                      ),
                      const SizedBox(height: 20),
                      TextField(
                        controller: _idCtrl,
                        decoration: const InputDecoration(labelText: 'Student ID', hintText: 'CS-01'),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _pinCtrl,
                        obscureText: true,
                        onSubmitted: (_) => _signIn(),
                        decoration: const InputDecoration(labelText: 'Passcode'),
                      ),
                      if (_error != null) ...[
                        const SizedBox(height: 12),
                        Text(_error!, style: const TextStyle(color: AppColors.danger, fontSize: 13)),
                      ],
                      const SizedBox(height: 18),
                      FilledButton(
                        onPressed: _loading ? null : _signIn,
                        child: _loading
                            ? const SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                            : const Text('Sign in'),
                      ),
                    ],
                  ),
                ),
              ),
              if (_sampleAccounts.isNotEmpty) ...[
                const SizedBox(height: 12),
                Card(
                  child: ExpansionTile(
                    title: const Text('Sample accounts', style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w500)),
                    childrenPadding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
                    children: _sampleAccounts.map((a) {
                      return ListTile(
                        dense: true,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        title: Text('${a['id']} · ${a['nickname']}', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                        subtitle: Text('${a['department']} · PIN ${a['pin']}', style: const TextStyle(fontSize: 12)),
                        trailing: const Icon(Icons.chevron_right_rounded, size: 18),
                        onTap: () {
                          _idCtrl.text = a['id'].toString();
                          _pinCtrl.text = a['pin'].toString();
                        },
                      );
                    }).toList(),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildWorkspace() {
    final dash = _dashboard!;
    final student = Map<String, dynamic>.from(dash['student']);
    final mastery = List<Map<String, dynamic>>.from(dash['mastery'] ?? []);
    final readiness = Map<String, dynamic>.from(dash['readiness'] ?? {});
    final priorities = List<Map<String, dynamic>>.from(dash['priorities'] ?? []);
    final attempts = List<Map<String, dynamic>>.from(dash['attempts'] ?? []);
    final traces = List<Map<String, dynamic>>.from(dash['traces'] ?? []);

    final topPriority = priorities.isNotEmpty ? priorities.first : null;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1180),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Top header bar
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                runSpacing: 10,
                spacing: 12,
                children: [
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${student['nickname']} · ${student['id']}',
                        style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
                      ),
                      Text(
                        '${student['department']} · ${student['xp_points']} pts',
                        style: const TextStyle(fontSize: 13, color: AppColors.textMuted),
                      ),
                    ],
                  ),
                  Wrap(
                    spacing: 8,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      SegmentedButton<String>(
                        segments: const [
                          ButtonSegment(value: 'en', label: Text('English')),
                          ButtonSegment(value: 'tanglish', label: Text('Tanglish')),
                        ],
                        selected: {_lang},
                        onSelectionChanged: (s) => _changeLang(s.first),
                      ),
                      OutlinedButton(onPressed: _signOut, child: const Text('Sign out')),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 16),

              // Stats strip
              ResponsiveStatGrid(
                children: [
                  StatCard(label: 'Readiness', value: '${readiness['score'] ?? 0}%', note: readiness['tier']?.toString()),
                  StatCard(label: 'Mastered', value: '${readiness['mastered'] ?? 0}/5', note: 'core topics'),
                  StatCard(label: 'Average score', value: '${readiness['accuracy_pct'] ?? 0}%', note: '${attempts.length} quizzes'),
                  StatCard(
                    label: 'Next focus',
                    value: topPriority != null ? _cap(topPriority['concept'].toString()) : '—',
                    note: topPriority != null ? '~${topPriority['est_minutes']} min' : null,
                  ),
                ],
              ),
              const SizedBox(height: 16),

              // Prerequisite chain
              PrerequisiteChain(
                mastery: mastery,
                focusConcept: _selectedConcept,
                onSelect: _selectConcept,
              ),
              const SizedBox(height: 18),

              // Underline-style inner section switcher
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: SegmentedButton<int>(
                  segments: const [
                    ButtonSegment(value: 0, label: Text('Study')),
                    ButtonSegment(value: 1, label: Text('Quiz')),
                    ButtonSegment(value: 2, label: Text('Skills')),
                    ButtonSegment(value: 3, label: Text('Progress')),
                    ButtonSegment(value: 4, label: Text('Log')),
                  ],
                  selected: {_tabIndex},
                  onSelectionChanged: (s) => setState(() => _tabIndex = s.first),
                ),
              ),
              if (_loading) ...[
                const SizedBox(height: 8),
                const LinearProgressIndicator(minHeight: 2),
              ],
              if (_error != null) ...[
                const SizedBox(height: 10),
                Text(_error!, style: const TextStyle(color: AppColors.danger)),
              ],
              const SizedBox(height: 16),

              if (_tabIndex == 0) _buildStudyTab(priorities, mastery),
              if (_tabIndex == 1) _buildQuizTab(),
              if (_tabIndex == 2) _buildSkillsTab(dash),
              if (_tabIndex == 3) _buildProgressTab(mastery, attempts),
              if (_tabIndex == 4) ActivityLogList(traces: traces),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildStudyTab(List<Map<String, dynamic>> priorities, List<Map<String, dynamic>> mastery) {
    final lesson = _lessonData;
    final cycle = _cycleResult;
    final currentRow = mastery.firstWhere(
      (r) => r['concept_id'].toString() == _selectedConcept,
      orElse: () => {},
    );
    final flagged = (currentRow['flagged_for_faculty'] ?? 0) == 1;

    final mainCol = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 10,
          runSpacing: 10,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            SizedBox(
              width: 210,
              child: DropdownButtonFormField<String>(
                initialValue: _selectedConcept,
                decoration: const InputDecoration(labelText: 'Topic', isDense: true),
                items: const ['variables', 'conditions', 'loops', 'functions', 'recursion']
                    .map((c) => DropdownMenuItem(value: c, child: Text(_cap(c))))
                    .toList(),
                onChanged: (v) {
                  if (v != null) _selectConcept(v);
                },
              ),
            ),
            FilledButton(
              onPressed: _loading ? null : _runCycle,
              child: const Text('Find gap & build plan'),
            ),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'concise_example', label: Text('Summary')),
                ButtonSegment(value: 'trace_walkthrough', label: Text('Walkthrough')),
              ],
              selected: {_strategy},
              onSelectionChanged: (s) {
                setState(() => _strategy = s.first);
                _selectConcept(_selectedConcept);
              },
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (flagged)
          Container(
            width: double.infinity,
            margin: const EdgeInsets.only(bottom: 12),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: AppColors.warnSoft, borderRadius: BorderRadius.circular(10), border: Border.all(color: AppColors.warnBorder)),
            child: const Text(
              'Retries are paused on this topic after 2 unsuccessful attempts. Visit office hours to review and unlock a fresh attempt.',
              style: TextStyle(fontSize: 13, color: AppColors.warn),
            ),
          ),
        if (cycle != null && cycle['catchup'] != null)
          Container(
            width: double.infinity,
            margin: const EdgeInsets.only(bottom: 12),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(10)),
            child: Text(cycle['catchup']['welcome_message'].toString(), style: const TextStyle(fontSize: 13)),
          ),
        if (lesson != null)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(lesson['title']?.toString() ?? '', style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w700)),
                  const SizedBox(height: 8),
                  Text(lesson['explanation']?.toString() ?? '', style: const TextStyle(fontSize: 14, height: 1.5)),
                  const SizedBox(height: 8),
                  Text(
                    'Key point: ${lesson['takeaway'] ?? ''}',
                    style: const TextStyle(fontSize: 13, color: AppColors.primary, fontWeight: FontWeight.w600),
                  ),
                ],
              ),
            ),
          ),
        const SizedBox(height: 12),
        if (_traceData != null) CodeTraceStepper(trace: _traceData!),
      ],
    );

    final sideCol = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Study queue', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                const SizedBox(height: 8),
                ...priorities.map((p) {
                  final best = p['best_score'];
                  return ListTile(
                    dense: true,
                    contentPadding: EdgeInsets.zero,
                    title: Text(_cap(p['concept'].toString()), style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600)),
                    subtitle: Text('${p['status']} · ~${p['est_minutes']}m', style: const TextStyle(fontSize: 12)),
                    trailing: Text(best != null ? '$best/5' : '—', style: const TextStyle(fontWeight: FontWeight.w600)),
                    onTap: () => _selectConcept(p['concept'].toString()),
                  );
                }),
              ],
            ),
          ),
        ),
        if (cycle != null && cycle['plan'] != null) ...[
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Recovery plan (~${cycle['plan']['estimated_minutes']} min)', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                  const SizedBox(height: 8),
                  ...List<String>.from(cycle['plan']['steps']).map(
                    (s) => Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Text(s, style: const TextStyle(fontSize: 13, height: 1.4)),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ],
    );

    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth >= 900) {
          return Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(flex: 17, child: mainCol),
              const SizedBox(width: 16),
              Expanded(flex: 8, child: sideCol),
            ],
          );
        }
        return Column(children: [mainCol, const SizedBox(height: 16), sideCol]);
      },
    );
  }

  Widget _buildQuizTab() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 10,
          runSpacing: 10,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            SizedBox(
              width: 210,
              child: DropdownButtonFormField<String>(
                initialValue: _quizConcept,
                decoration: const InputDecoration(labelText: 'Topic', isDense: true),
                items: const ['variables', 'conditions', 'loops', 'functions', 'recursion']
                    .map((c) => DropdownMenuItem(value: c, child: Text(_cap(c))))
                    .toList(),
                onChanged: (v) {
                  if (v != null) {
                    setState(() {
                      _quizConcept = v;
                      _quizQuestions = [];
                      _quizResult = null;
                    });
                  }
                },
              ),
            ),
            FilledButton(
              onPressed: _loading ? null : () => _startQuiz('full'),
              child: const Text('Start 5-question quiz'),
            ),
            OutlinedButton(
              onPressed: _loading ? null : () => _startQuiz('drill'),
              child: const Text('3-question drill'),
            ),
          ],
        ),
        const SizedBox(height: 14),
        if (_quizQuestions.isEmpty)
          const Text(
            'Choose a 5-question quiz (4/5 passes) or a quick 3-question practice drill.',
            style: TextStyle(color: AppColors.textMuted),
          ),
        for (int i = 0; i < _quizQuestions.length; i++) _buildQuestionCard(i, _quizQuestions[i]),
        if (_quizQuestions.isNotEmpty) ...[
          const SizedBox(height: 8),
          SizedBox(
            width: double.infinity,
            child: FilledButton(
              onPressed: _loading ? null : _submitQuiz,
              child: const Text('Submit answers'),
            ),
          ),
        ],
        if (_quizResult != null) ...[
          const SizedBox(height: 16),
          _buildQuizResultCard(_quizResult!),
        ],
      ],
    );
  }

  Widget _buildQuestionCard(int idx, Map<String, dynamic> q) {
    final qid = q['id'].toString();
    final code = (q['code_snippet'] ?? '').toString();
    final options = List<Map<String, dynamic>>.from(q['options'] ?? []);
    final hint = (_lang == 'tanglish' ? q['hint_tanglish'] : q['hint_en'])?.toString() ?? '';

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('${idx + 1}. ${q['prompt']}', style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w600)),
            if (code.isNotEmpty) ...[
              const SizedBox(height: 8),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(color: AppColors.codeBg, borderRadius: BorderRadius.circular(8)),
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Text(code, style: const TextStyle(fontFamily: 'monospace', fontSize: 13, color: AppColors.codeText)),
                ),
              ),
            ],
            const SizedBox(height: 6),
            RadioGroup<String>(
              groupValue: _answers[qid],
              onChanged: (v) {
                if (v != null) setState(() => _answers[qid] = v);
              },
              child: Column(
                children: options
                    .map((o) => RadioListTile<String>(
                          dense: true,
                          contentPadding: EdgeInsets.zero,
                          value: o['id'].toString(),
                          title: Text('${o['id']}: ${o['text']}', style: const TextStyle(fontSize: 13.5)),
                        ))
                    .toList(),
              ),
            ),
            if (hint.isNotEmpty)
              Text('Hint: $hint', style: const TextStyle(fontSize: 12, color: AppColors.textMuted)),
          ],
        ),
      ),
    );
  }

  Widget _buildQuizResultCard(Map<String, dynamic> res) {
    final grade = Map<String, dynamic>.from(res['grade']);
    final outcome = Map<String, dynamic>.from(res['outcome']);
    final passed = grade['passed'] == true;
    final expls = List<String>.from((_lang == 'tanglish' ? grade['explanations_tanglish'] : grade['explanations_en']) ?? []);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: passed ? AppColors.successSoft : AppColors.warnSoft,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: passed ? AppColors.successBorder : AppColors.warnBorder),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Score: ${grade['score']}/${grade['total']} (${grade['percent']}%) · ${passed ? 'Passed' : 'Needs review'} (+${res['xp_added']} pts)',
            style: TextStyle(fontWeight: FontWeight.w700, color: passed ? AppColors.success : AppColors.warn),
          ),
          if (outcome['unlock_next'] != null) ...[
            const SizedBox(height: 6),
            Text('Unlocked next topic: ${_cap(outcome['unlock_next'].toString())}'),
          ],
          if (outcome['trace_back_to'] != null) ...[
            const SizedBox(height: 6),
            Text('Recommended prerequisite review: ${_cap(outcome['trace_back_to'].toString())}'),
          ],
          if (expls.isNotEmpty) ...[
            const SizedBox(height: 8),
            ...expls.map((e) => Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text('• $e', style: const TextStyle(fontSize: 13)),
                )),
          ],
        ],
      ),
    );
  }

  Widget _buildSkillsTab(Map<String, dynamic> dash) {
    final doneIds = {
      for (final p in List<Map<String, dynamic>>.from(dash['module_progress'] ?? []))
        if ((p['badge_earned'] ?? 0) == 1) p['module_id'].toString(),
    };
    final sid = _student!['id'].toString();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('${doneIds.length} of ${_modules.length} modules completed', style: const TextStyle(fontWeight: FontWeight.w600)),
        const SizedBox(height: 6),
        LinearProgressIndicator(value: _modules.isEmpty ? 0 : doneIds.length / _modules.length, minHeight: 8),
        const SizedBox(height: 14),
        ..._modules.map((m) {
          final mid = m['id'].toString();
          final done = doneIds.contains(mid);
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ExpansionTile(
              title: Text('${m['title']}${done ? ' (Completed)' : ''}', style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w600)),
              subtitle: Text(m['goal'].toString(), style: const TextStyle(fontSize: 12.5, color: AppColors.textMuted)),
              childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
              children: [
                Align(
                  alignment: Alignment.centerLeft,
                  child: Text(m['coach_tip']?.toString() ?? '', style: const TextStyle(fontSize: 12.5, color: AppColors.primary)),
                ),
                const SizedBox(height: 10),
                if (m['type'] == 'docs_search') ...[
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _docsCtrl,
                          decoration: const InputDecoration(hintText: 'Try: range, scope, recursion, return'),
                          onSubmitted: (v) async {
                            final hits = await widget.api.searchDocs(v);
                            if (mounted) setState(() => _docResults = hits);
                          },
                        ),
                      ),
                      const SizedBox(width: 8),
                      FilledButton(
                        onPressed: () async {
                          final hits = await widget.api.searchDocs(_docsCtrl.text);
                          if (mounted) setState(() => _docResults = hits);
                        },
                        child: const Text('Search'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  ..._docResults.map((d) => ListTile(
                        dense: true,
                        title: Text(d['title'].toString(), style: const TextStyle(fontWeight: FontWeight.w600)),
                        subtitle: Text(d['summary'].toString()),
                      )),
                  if (_docResults.isNotEmpty && !done)
                    Align(
                      alignment: Alignment.centerRight,
                      child: FilledButton(
                        onPressed: () async {
                          await widget.api.completeModule(sid, mid);
                          await _refreshAll();
                        },
                        child: const Text('Mark complete'),
                      ),
                    ),
                ] else if (m['type'] == 'study_check') ...[
                  TextField(
                    controller: _sprintCtrl,
                    decoration: InputDecoration(labelText: 'Type: ${m['target_phrase']}'),
                  ),
                  const SizedBox(height: 8),
                  Align(
                    alignment: Alignment.centerRight,
                    child: FilledButton(
                      onPressed: () async {
                        if (_sprintCtrl.text.trim().toUpperCase() == m['target_phrase'].toString().toUpperCase()) {
                          await widget.api.completeModule(sid, mid);
                          await _refreshAll();
                        }
                      },
                      child: const Text('Confirm'),
                    ),
                  ),
                ] else if (m['type'] == 'mcq_module') ...[
                  Align(
                    alignment: Alignment.centerLeft,
                    child: Text(m['prompt'].toString(), style: const TextStyle(fontWeight: FontWeight.w600)),
                  ),
                  const SizedBox(height: 6),
                  ...List<Map<String, dynamic>>.from(m['options']).map((o) => ListTile(
                        dense: true,
                        title: Text('${o['id']}: ${o['label']}', style: const TextStyle(fontSize: 13.5)),
                        onTap: () async {
                          if (o['correct'] == true && !done) {
                            await widget.api.completeModule(sid, mid);
                            await _refreshAll();
                          } else if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m['tip'].toString())));
                          }
                        },
                      )),
                ],
              ],
            ),
          );
        }),
      ],
    );
  }

  Widget _buildProgressTab(List<Map<String, dynamic>> mastery, List<Map<String, dynamic>> attempts) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Topic scores (first vs best)', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14.5)),
                const SizedBox(height: 10),
                ...mastery.map((m) {
                  final best = (m['best_score'] as num?)?.toDouble() ?? 0;
                  final base = m['baseline_score'];
                  return SimpleBarRow(
                    label: _cap(m['concept_id'].toString()),
                    value: best,
                    maxValue: 5,
                    trailing: base != null ? '$base → ${best.toInt()}/5' : '—',
                    color: m['status'] == 'mastered' ? AppColors.success : AppColors.primary,
                  );
                }),
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Download study sheet', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 14.5)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: const ['variables', 'conditions', 'loops', 'functions', 'recursion']
                      .map((c) => OutlinedButton(
                            onPressed: () => launchUrl(
                              Uri.parse(widget.api.materialUrl('/api/materials/sheet/$c?lang=$_lang&key=false')),
                              mode: LaunchMode.externalApplication,
                            ),
                            child: Text(_cap(c)),
                          ))
                      .toList(),
                ),
              ],
            ),
          ),
        ),
        if (attempts.isNotEmpty) ...[
          const SizedBox(height: 14),
          Card(
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: DataTable(
                columns: const [
                  DataColumn(label: Text('Topic')),
                  DataColumn(label: Text('Score')),
                  DataColumn(label: Text('Result')),
                  DataColumn(label: Text('Errors')),
                ],
                rows: attempts.map((a) {
                  final errs = List<String>.from(a['misconceptions'] ?? []);
                  return DataRow(cells: [
                    DataCell(Text(_cap(a['concept_id'].toString()))),
                    DataCell(Text('${a['score']}/${a['total']}')),
                    DataCell(Text(a['passed'] == 1 ? 'Passed' : 'Review')),
                    DataCell(Text(errs.isEmpty ? 'None' : errs.join(', '))),
                  ]);
                }).toList(),
              ),
            ),
          ),
        ],
      ],
    );
  }

  String _cap(String s) => s.isEmpty ? s : s[0].toUpperCase() + s.substring(1);
}
