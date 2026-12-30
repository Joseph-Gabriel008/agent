import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/shared_widgets.dart';

class InstructorScreen extends StatefulWidget {
  final GapFinderApi api;
  const InstructorScreen({super.key, required this.api});

  @override
  State<InstructorScreen> createState() => _InstructorScreenState();
}

class _InstructorScreenState extends State<InstructorScreen> {
  final _userCtrl = TextEditingController(text: 'faculty');
  final _passCtrl = TextEditingController();
  final _newNameCtrl = TextEditingController();
  final _newDeptCtrl = TextEditingController(text: 'CSE - Year 2');
  final _newPinCtrl = TextEditingController(text: '1234');
  final _msgNoteCtrl = TextEditingController(text: 'quick walkthrough could help');

  bool _signedIn = false;
  bool _loading = false;
  String? _error;
  String? _notice;

  int _tabIndex = 0;
  Map<String, dynamic>? _summary;
  List<Map<String, dynamic>> _messages = [];
  List<Map<String, dynamic>> _traces = [];

  DateTime _attDate = DateTime.now();
  Map<String, String> _attStatuses = {};

  String? _inspectId;
  Map<String, dynamic>? _inspectData;

  String _draftConcept = 'functions';
  String _draftLang = 'en';
  String _newLang = 'en';
  bool _newMentor = false;

  @override
  void dispose() {
    _userCtrl.dispose();
    _passCtrl.dispose();
    _newNameCtrl.dispose();
    _newDeptCtrl.dispose();
    _newPinCtrl.dispose();
    _msgNoteCtrl.dispose();
    super.dispose();
  }

  String _fmtDate(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  Future<void> _signIn() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await widget.api.instructorLogin(_userCtrl.text.trim(), _passCtrl.text);
      _signedIn = true;
      await _loadAll();
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _loadAll() async {
    final summary = await widget.api.getInstructorSummary();
    final msgs = await widget.api.getMessages();
    final traces = await widget.api.getTraces();
    final att = await widget.api.getAttendanceForDate(_fmtDate(_attDate));
    final students = List<Map<String, dynamic>>.from(summary['students'] ?? []);
    if (_inspectId == null && students.isNotEmpty) {
      _inspectId = students.first['ID'].toString();
    }
    Map<String, dynamic>? ins;
    if (_inspectId != null) {
      ins = await widget.api.inspectStudent(_inspectId!);
    }
    if (!mounted) return;
    setState(() {
      _summary = summary;
      _messages = msgs;
      _traces = traces;
      _attStatuses = att;
      _inspectData = ins;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (!_signedIn || _summary == null) {
      return Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 420),
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Text('Instructor sign in', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 18),
                    TextField(controller: _userCtrl, decoration: const InputDecoration(labelText: 'Username')),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _passCtrl,
                      obscureText: true,
                      onSubmitted: (_) => _signIn(),
                      decoration: const InputDecoration(labelText: 'Password'),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 10),
                      Text(_error!, style: const TextStyle(color: AppColors.danger, fontSize: 13)),
                    ],
                    const SizedBox(height: 18),
                    FilledButton(onPressed: _loading ? null : _signIn, child: const Text('Sign in')),
                  ],
                ),
              ),
            ),
          ),
        ),
      );
    }

    final kpis = Map<String, dynamic>.from(_summary!['kpis']);
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1180),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 12,
                runSpacing: 8,
                children: [
                  const Text('Cohort overview', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
                  OutlinedButton(
                    onPressed: () => setState(() => _signedIn = false),
                    child: const Text('Sign out'),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              ResponsiveStatGrid(
                children: [
                  StatCard(label: 'Students', value: '${kpis['total_students']}'),
                  StatCard(label: 'Open check-ins', value: '${kpis['active_flags']}'),
                  StatCard(label: 'Attendance (14d)', value: '${kpis['avg_attendance_pct']}%'),
                  StatCard(label: 'Avg gain', value: '+${kpis['avg_gain']}', note: 'out of 5'),
                  StatCard(label: 'Modules done', value: '${kpis['total_badges']}'),
                ],
              ),
              const SizedBox(height: 16),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: SegmentedButton<int>(
                  segments: const [
                    ButtonSegment(value: 0, label: Text('Overview')),
                    ButtonSegment(value: 1, label: Text('Students')),
                    ButtonSegment(value: 2, label: Text('Analytics')),
                    ButtonSegment(value: 3, label: Text('Messages')),
                    ButtonSegment(value: 4, label: Text('Materials')),
                    ButtonSegment(value: 5, label: Text('System')),
                  ],
                  selected: {_tabIndex},
                  onSelectionChanged: (s) => setState(() {
                    _tabIndex = s.first;
                    _notice = null;
                  }),
                ),
              ),
              if (_notice != null) ...[
                const SizedBox(height: 10),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(color: AppColors.successSoft, borderRadius: BorderRadius.circular(8)),
                  child: Text(_notice!, style: const TextStyle(color: AppColors.success, fontSize: 13)),
                ),
              ],
              const SizedBox(height: 16),
              if (_tabIndex == 0) _buildOverview(),
              if (_tabIndex == 1) _buildStudentInspector(),
              if (_tabIndex == 2) _buildAnalytics(),
              if (_tabIndex == 3) _buildMessages(),
              if (_tabIndex == 4) _buildMaterials(),
              if (_tabIndex == 5) _buildSystem(),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildOverview() {
    final flags = List<Map<String, dynamic>>.from(_summary!['flags'] ?? []);
    final students = List<Map<String, dynamic>>.from(_summary!['students'] ?? []);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (flags.isNotEmpty) ...[
          const Text('Check-ins', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 15)),
          const SizedBox(height: 8),
          ...flags.map((f) => Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: ListTile(
                  title: Text('${f['student_id']} · ${f['reason_code']}', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                  subtitle: Text(f['detail'].toString(), style: const TextStyle(fontSize: 12.5)),
                  trailing: OutlinedButton(
                    onPressed: () async {
                      await widget.api.resolveFlag(f['id'] as int);
                      await _loadAll();
                    },
                    child: const Text('Resolve'),
                  ),
                ),
              )),
          const SizedBox(height: 14),
        ],
        Card(
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: DataTable(
              columns: const [
                DataColumn(label: Text('ID')),
                DataColumn(label: Text('Name')),
                DataColumn(label: Text('Dept')),
                DataColumn(label: Text('Mastered')),
                DataColumn(label: Text('Attendance')),
                DataColumn(label: Text('Flags')),
              ],
              rows: students
                  .map((s) => DataRow(cells: [
                        DataCell(Text(s['ID'].toString())),
                        DataCell(Text(s['Handle'].toString())),
                        DataCell(Text(s['Dept'].toString())),
                        DataCell(Text('${s['Mastered (/5)']}/5')),
                        DataCell(Text('${s['14d Attendance %']}%')),
                        DataCell(Text(s['Check-In Flags'].toString())),
                      ]))
                  .toList(),
            ),
          ),
        ),
        const SizedBox(height: 16),
        LayoutBuilder(
          builder: (context, constraints) {
            final attCard = Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('Attendance · ${_fmtDate(_attDate)}', style: const TextStyle(fontWeight: FontWeight.w600)),
                        TextButton(
                          onPressed: () async {
                            final picked = await showDatePicker(
                              context: context,
                              initialDate: _attDate,
                              firstDate: DateTime(2025),
                              lastDate: DateTime.now().add(const Duration(days: 1)),
                            );
                            if (picked != null) {
                              _attDate = picked;
                              final att = await widget.api.getAttendanceForDate(_fmtDate(picked));
                              if (mounted) setState(() => _attStatuses = att);
                            }
                          },
                          child: const Text('Change date'),
                        ),
                      ],
                    ),
                    ...students.map((s) {
                      final sid = s['ID'].toString();
                      final cur = _attStatuses[sid] ?? 'present';
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(child: Text('$sid · ${s['Handle']}', style: const TextStyle(fontSize: 13.5))),
                            SegmentedButton<String>(
                              segments: const [
                                ButtonSegment(value: 'present', label: Text('P')),
                                ButtonSegment(value: 'absent', label: Text('A')),
                              ],
                              selected: {cur},
                              onSelectionChanged: (v) => setState(() => _attStatuses[sid] = v.first),
                            ),
                          ],
                        ),
                      );
                    }),
                    const SizedBox(height: 10),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton(
                        onPressed: () async {
                          final entries = students
                              .map((s) => {'student_id': s['ID'].toString(), 'status': _attStatuses[s['ID'].toString()] ?? 'present'})
                              .toList();
                          final saved = await widget.api.saveBulkAttendance(_fmtDate(_attDate), entries);
                          await _loadAll();
                          setState(() => _notice = 'Saved attendance for $saved students.');
                        },
                        child: const Text('Save attendance'),
                      ),
                    ),
                  ],
                ),
              ),
            );

            final addCard = Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Add student', style: TextStyle(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 10),
                    TextField(controller: _newNameCtrl, decoration: const InputDecoration(labelText: 'Name / handle', isDense: true)),
                    const SizedBox(height: 8),
                    TextField(controller: _newDeptCtrl, decoration: const InputDecoration(labelText: 'Department', isDense: true)),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            initialValue: _newLang,
                            decoration: const InputDecoration(labelText: 'Language', isDense: true),
                            items: const [
                              DropdownMenuItem(value: 'en', child: Text('English')),
                              DropdownMenuItem(value: 'tanglish', child: Text('Tanglish')),
                            ],
                            onChanged: (v) => setState(() => _newLang = v ?? 'en'),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: TextField(controller: _newPinCtrl, obscureText: true, decoration: const InputDecoration(labelText: 'Passcode', isDense: true)),
                        ),
                      ],
                    ),
                    CheckboxListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      value: _newMentor,
                      onChanged: (v) => setState(() => _newMentor = v ?? false),
                      title: const Text('Peer mentor', style: TextStyle(fontSize: 13)),
                    ),
                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton(
                        onPressed: () async {
                          if (_newNameCtrl.text.trim().isEmpty || _newPinCtrl.text.trim().length < 4) return;
                          await widget.api.addStudent(
                            nickname: _newNameCtrl.text.trim(),
                            department: _newDeptCtrl.text.trim(),
                            lang: _newLang,
                            pin: _newPinCtrl.text.trim(),
                            peerMentor: _newMentor,
                          );
                          _newNameCtrl.clear();
                          await _loadAll();
                          setState(() => _notice = 'Student added.');
                        },
                        child: const Text('Add'),
                      ),
                    ),
                  ],
                ),
              ),
            );

            if (constraints.maxWidth >= 860) {
              return Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(flex: 13, child: attCard),
                  const SizedBox(width: 14),
                  Expanded(flex: 9, child: addCard),
                ],
              );
            }
            return Column(children: [attCard, const SizedBox(height: 14), addCard]);
          },
        ),
      ],
    );
  }

  Widget _buildStudentInspector() {
    final students = List<Map<String, dynamic>>.from(_summary!['students'] ?? []);
    if (students.isEmpty || _inspectData == null) return const Text('No student selected.');

    final mastery = List<Map<String, dynamic>>.from(_inspectData!['mastery'] ?? []);
    final strip = List<Map<String, dynamic>>.from(_inspectData!['attendance_strip'] ?? []);
    final attempts = List<Map<String, dynamic>>.from(_inspectData!['attempts'] ?? []);
    final flagged = mastery.where((m) => (m['flagged_for_faculty'] ?? 0) == 1).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 290,
          child: DropdownButtonFormField<String>(
            initialValue: _inspectId,
            decoration: const InputDecoration(labelText: 'Student', isDense: true),
            items: students
                .map((s) => DropdownMenuItem(value: s['ID'].toString(), child: Text('${s['ID']} · ${s['Handle']}')))
                .toList(),
            onChanged: (v) async {
              if (v == null) return;
              final ins = await widget.api.inspectStudent(v);
              if (mounted) {
                setState(() {
                  _inspectId = v;
                  _inspectData = ins;
                });
              }
            },
          ),
        ),
        const SizedBox(height: 14),
        PrerequisiteChain(mastery: mastery),
        const SizedBox(height: 14),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('14-day attendance', style: TextStyle(fontWeight: FontWeight.w600)),
                const SizedBox(height: 8),
                AttendanceStrip(records: strip),
                if (flagged.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  Wrap(
                    spacing: 8,
                    children: flagged
                        .map((f) => FilledButton(
                              onPressed: () async {
                                await widget.api.unlockRetry(_inspectId!, f['concept_id'].toString());
                                await _loadAll();
                                setState(() => _notice = 'Retry unlocked for ${f['concept_id']}.');
                              },
                              child: Text('Unlock retry: ${f['concept_id']}'),
                            ))
                        .toList(),
                  ),
                ],
                const SizedBox(height: 10),
                OutlinedButton(
                  onPressed: () async {
                    final focus = flagged.isNotEmpty ? flagged.first['concept_id'].toString() : 'functions';
                    await widget.api.createMessage(_inspectId!, focus, 'en', 'office-hours walkthrough');
                    await _loadAll();
                    setState(() => _notice = 'Draft created in Messages tab.');
                  },
                  child: const Text('Draft check-in message'),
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
                  DataColumn(label: Text('Errors')),
                ],
                rows: attempts.map((a) {
                  final errs = List<String>.from(a['misconceptions'] ?? []);
                  return DataRow(cells: [
                    DataCell(Text(a['concept_id'].toString())),
                    DataCell(Text('${a['score']}/${a['total']}')),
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

  Widget _buildAnalytics() {
    final concepts = List<Map<String, dynamic>>.from(_summary!['concepts'] ?? []);
    final miscs = List<Map<String, dynamic>>.from(_summary!['misconceptions'] ?? []);
    final maxMisc = miscs.isEmpty ? 1.0 : ((miscs.first['Occurrences'] as num).toDouble());

    return LayoutBuilder(
      builder: (context, constraints) {
        final left = Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Average score by topic', style: TextStyle(fontWeight: FontWeight.w600)),
                const SizedBox(height: 10),
                ...concepts.map((c) => SimpleBarRow(
                      label: c['Concept'].toString(),
                      value: (c['Avg Score (/5)'] as num).toDouble(),
                      maxValue: 5,
                      trailing: '${c['Avg Score (/5)']}/5 (${c['Pass Rate %']}%)',
                    )),
              ],
            ),
          ),
        );
        final right = Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Frequent errors', style: TextStyle(fontWeight: FontWeight.w600)),
                const SizedBox(height: 10),
                if (miscs.isEmpty)
                  const Text('No errors recorded yet.', style: TextStyle(color: AppColors.textMuted))
                else
                  ...miscs.map((m) => SimpleBarRow(
                        label: m['Misconception Code'].toString(),
                        value: (m['Occurrences'] as num).toDouble(),
                        maxValue: maxMisc,
                        trailing: '${m['Occurrences']}',
                        color: AppColors.danger,
                      )),
              ],
            ),
          ),
        );
        if (constraints.maxWidth >= 820) {
          return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [Expanded(child: left), const SizedBox(width: 14), Expanded(child: right)]);
        }
        return Column(children: [left, const SizedBox(height: 14), right]);
      },
    );
  }

  Widget _buildMessages() {
    final students = List<Map<String, dynamic>>.from(_summary!['students'] ?? []);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (students.isNotEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Wrap(
                spacing: 10,
                runSpacing: 10,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  SizedBox(
                    width: 180,
                    child: DropdownButtonFormField<String>(
                      initialValue: _draftConcept,
                      decoration: const InputDecoration(labelText: 'Topic', isDense: true),
                      items: const ['variables', 'conditions', 'loops', 'functions', 'recursion']
                          .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                          .toList(),
                      onChanged: (v) => setState(() => _draftConcept = v ?? 'functions'),
                    ),
                  ),
                  SizedBox(
                    width: 140,
                    child: DropdownButtonFormField<String>(
                      initialValue: _draftLang,
                      decoration: const InputDecoration(labelText: 'Language', isDense: true),
                      items: const [
                        DropdownMenuItem(value: 'en', child: Text('English')),
                        DropdownMenuItem(value: 'tanglish', child: Text('Tanglish')),
                      ],
                      onChanged: (v) => setState(() => _draftLang = v ?? 'en'),
                    ),
                  ),
                  SizedBox(width: 240, child: TextField(controller: _msgNoteCtrl, decoration: const InputDecoration(labelText: 'Note', isDense: true))),
                  FilledButton(
                    onPressed: () async {
                      final sid = _inspectId ?? students.first['ID'].toString();
                      await widget.api.createMessage(sid, _draftConcept, _draftLang, _msgNoteCtrl.text.trim());
                      await _loadAll();
                    },
                    child: const Text('Create draft'),
                  ),
                ],
              ),
            ),
          ),
        const SizedBox(height: 12),
        ..._messages.map((d) => Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('${d['student_id']} · ${d['subject']}', style: const TextStyle(fontWeight: FontWeight.w600)),
                        Text(d['approved'] == 1 ? 'Approved' : 'Draft', style: TextStyle(fontSize: 12, color: d['approved'] == 1 ? AppColors.success : AppColors.warn)),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(d['body'].toString(), style: const TextStyle(fontSize: 13.5)),
                    if (d['approved'] != 1) ...[
                      const SizedBox(height: 8),
                      Align(
                        alignment: Alignment.centerRight,
                        child: OutlinedButton(
                          onPressed: () async {
                            await widget.api.approveMessage(d['id'] as int);
                            await _loadAll();
                          },
                          child: const Text('Approve'),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            )),
      ],
    );
  }

  Widget _buildMaterials() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            FilledButton(
              onPressed: () => launchUrl(Uri.parse(widget.api.materialUrl('/api/materials/booklet?lang=en')), mode: LaunchMode.externalApplication),
              child: const Text('Revision booklet (EN)'),
            ),
            OutlinedButton(
              onPressed: () => launchUrl(Uri.parse(widget.api.materialUrl('/api/materials/booklet?lang=tanglish')), mode: LaunchMode.externalApplication),
              child: const Text('Revision booklet (Tanglish)'),
            ),
            OutlinedButton(
              onPressed: () => launchUrl(Uri.parse(widget.api.materialUrl('/api/materials/csv/cohort')), mode: LaunchMode.externalApplication),
              child: const Text('Export cohort CSV'),
            ),
            OutlinedButton(
              onPressed: () => launchUrl(Uri.parse(widget.api.materialUrl('/api/materials/csv/errors')), mode: LaunchMode.externalApplication),
              child: const Text('Export errors CSV'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSystem() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            OutlinedButton(
              onPressed: () async {
                final res = await widget.api.checkModel();
                setState(() => _notice = '${res['message']} (${res['model']})');
              },
              child: const Text('Check model connection'),
            ),
            FilledButton(
              onPressed: () async {
                final res = await widget.api.checkRule();
                await _loadAll();
                setState(() => _notice = 'Blocked invalid loop — routed to ${res['enforced_agent']}.');
              },
              child: const Text('Verify retry rule override'),
            ),
          ],
        ),
        const SizedBox(height: 14),
        ActivityLogList(traces: _traces),
      ],
    );
  }
}
