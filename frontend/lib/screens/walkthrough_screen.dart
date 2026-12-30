import 'package:material_ui/material_ui.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/shared_widgets.dart';

class WalkthroughScreen extends StatefulWidget {
  final GapFinderApi api;
  const WalkthroughScreen({super.key, required this.api});

  @override
  State<WalkthroughScreen> createState() => _WalkthroughScreenState();
}

class _WalkthroughScreenState extends State<WalkthroughScreen> {
  Map<String, dynamic>? _data;
  int _step = 1;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = await widget.api.getWalkthrough();
      final steps = List<Map<String, dynamic>>.from(d['steps'] ?? []);
      if (mounted) {
        setState(() {
          _data = d;
          _step = steps.isEmpty ? 1 : steps.length;
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    }
  }

  List<Map<String, dynamic>> _mapState(int s) {
    final map = <String, Map<String, dynamic>>{
      'variables': {'concept_id': 'variables', 'status': 'mastered', 'best_score': 5},
      'conditions': {'concept_id': 'conditions', 'status': 'mastered', 'best_score': 4},
      'loops': {'concept_id': 'loops', 'status': 'mastered', 'best_score': 4},
      'functions': {'concept_id': 'functions', 'status': 'learning', 'best_score': null},
      'recursion': {'concept_id': 'recursion', 'status': 'learning', 'best_score': null},
    };
    if (s >= 2) map['recursion'] = {'concept_id': 'recursion', 'status': 'weak', 'best_score': 2};
    if (s >= 3) map['functions'] = {'concept_id': 'functions', 'status': 'weak', 'best_score': null};
    if (s >= 6) map['functions'] = {'concept_id': 'functions', 'status': 'mastered', 'best_score': 4};
    if (s >= 7) map['recursion'] = {'concept_id': 'recursion', 'status': 'learning', 'best_score': 2};
    if (s >= 8) map['recursion'] = {'concept_id': 'recursion', 'status': 'mastered', 'best_score': 5};
    return map.values.toList();
  }

  @override
  Widget build(BuildContext context) {
    if (_error != null) return Center(child: Text(_error!, style: const TextStyle(color: AppColors.danger)));
    if (_data == null) return const Center(child: CircularProgressIndicator());

    final steps = List<Map<String, dynamic>>.from(_data!['steps'] ?? []);
    final total = steps.length;
    final cur = _step.clamp(1, total);
    final activeConcept = steps[cur - 1]['target_concept']?.toString();

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1180),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Example walkthrough', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
              const SizedBox(height: 4),
              Text(_data!['description']?.toString() ?? '', style: const TextStyle(fontSize: 13.5, color: AppColors.textMuted)),
              const SizedBox(height: 16),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  OutlinedButton(onPressed: () => setState(() => _step = 1), child: const Text('First')),
                  OutlinedButton(onPressed: cur > 1 ? () => setState(() => _step = cur - 1) : null, child: const Text('Back')),
                  FilledButton(onPressed: cur < total ? () => setState(() => _step = cur + 1) : null, child: const Text('Next')),
                  OutlinedButton(onPressed: () => setState(() => _step = total), child: const Text('Show all')),
                ],
              ),
              const SizedBox(height: 14),
              PrerequisiteChain(mastery: _mapState(cur), focusConcept: activeConcept),
              const SizedBox(height: 10),
              LinearProgressIndicator(value: cur / total, minHeight: 6),
              const SizedBox(height: 4),
              Text('Step $cur of $total', style: const TextStyle(fontSize: 12, color: AppColors.textMuted)),
              const SizedBox(height: 14),
              ResponsiveStatGrid(
                children: [
                  const StatCard(label: 'Initial score', value: '2 / 5', note: 'Recursion'),
                  StatCard(
                    label: 'Current score',
                    value: cur >= 8 ? '5 / 5' : (cur >= 6 ? '4 / 5' : 'In progress'),
                    note: cur >= 8 ? 'Recursion mastered' : (cur >= 6 ? 'Functions mastered' : 'Reviewing prerequisite'),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              ActivityLogList(traces: steps.sublist(0, cur)),
            ],
          ),
        ),
      ),
    );
  }
}
