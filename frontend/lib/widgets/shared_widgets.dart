import 'package:material_ui/material_ui.dart';

import '../theme.dart';

class StatCard extends StatelessWidget {
  final String label;
  final String value;
  final String? note;

  const StatCard({super.key, required this.label, required this.value, this.note});

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(label, style: const TextStyle(fontSize: 12, color: AppColors.textMuted, fontWeight: FontWeight.w500)),
            const SizedBox(height: 4),
            Text(value, style: const TextStyle(fontSize: 22, color: AppColors.textPrimary, fontWeight: FontWeight.w700)),
            if (note != null && note!.isNotEmpty) ...[
              const SizedBox(height: 2),
              Text(note!, style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted)),
            ],
          ],
        ),
      ),
    );
  }
}

class ResponsiveStatGrid extends StatelessWidget {
  final List<Widget> children;
  const ResponsiveStatGrid({super.key, required this.children});

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final cols = constraints.maxWidth >= 900
            ? children.length.clamp(2, 5)
            : (constraints.maxWidth >= 520 ? 2 : 2);
        const spacing = 10.0;
        final itemWidth = (constraints.maxWidth - spacing * (cols - 1)) / cols;
        return Wrap(
          spacing: spacing,
          runSpacing: spacing,
          children: children.map((w) => SizedBox(width: itemWidth, child: w)).toList(),
        );
      },
    );
  }
}

class PrerequisiteChain extends StatelessWidget {
  final List<Map<String, dynamic>> mastery;
  final String? focusConcept;
  final ValueChanged<String>? onSelect;

  const PrerequisiteChain({
    super.key,
    required this.mastery,
    this.focusConcept,
    this.onSelect,
  });

  static const _order = ['variables', 'conditions', 'loops', 'functions', 'recursion'];
  static const _labels = {
    'variables': 'Variables',
    'conditions': 'Conditions',
    'loops': 'Loops',
    'functions': 'Functions',
    'recursion': 'Recursion',
  };
  static const _statusText = {
    'mastered': 'Mastered',
    'learning': 'In progress',
    'weak': 'Needs review',
    'locked': 'Not started',
  };

  @override
  Widget build(BuildContext context) {
    final byId = {for (final r in mastery) r['concept_id'].toString(): r};

    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: [
          for (int i = 0; i < _order.length; i++) ...[
            _buildNode(_order[i], byId[_order[i]]),
            if (i < _order.length - 1)
              const Padding(
                padding: EdgeInsets.symmetric(horizontal: 6),
                child: Icon(Icons.arrow_forward_rounded, size: 16, color: AppColors.textMuted),
              ),
          ],
        ],
      ),
    );
  }

  Widget _buildNode(String id, Map<String, dynamic>? row) {
    final status = (row?['status'] ?? 'locked').toString();
    final best = row?['best_score'];
    final scoreTxt = best != null ? '$best/5' : '—';
    final isFocused = id == focusConcept;

    Color bg = AppColors.surface;
    Color border = AppColors.border;
    switch (status) {
      case 'mastered':
        bg = AppColors.successSoft;
        border = AppColors.successBorder;
      case 'learning':
        bg = AppColors.warnSoft;
        border = AppColors.warnBorder;
      case 'weak':
        bg = AppColors.dangerSoft;
        border = AppColors.dangerBorder;
    }

    return InkWell(
      onTap: onSelect == null ? null : () => onSelect!(id),
      borderRadius: BorderRadius.circular(10),
      child: Container(
        width: 142,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: bg,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(
            color: isFocused ? AppColors.primary : border,
            width: isFocused ? 2 : 1,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              _labels[id] ?? id,
              style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: AppColors.textPrimary),
            ),
            const SizedBox(height: 3),
            Text(
              '${_statusText[status] ?? status} · $scoreTxt',
              style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted),
            ),
          ],
        ),
      ),
    );
  }
}

class CodeTraceStepper extends StatefulWidget {
  final Map<String, dynamic> trace;
  const CodeTraceStepper({super.key, required this.trace});

  @override
  State<CodeTraceStepper> createState() => _CodeTraceStepperState();
}

class _CodeTraceStepperState extends State<CodeTraceStepper> {
  int _step = 0;

  @override
  void didUpdateWidget(covariant CodeTraceStepper oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.trace['title'] != widget.trace['title']) {
      _step = 0;
    }
  }

  @override
  Widget build(BuildContext context) {
    final code = List<String>.from(widget.trace['code'] ?? []);
    final steps = List<Map<String, dynamic>>.from(widget.trace['steps'] ?? []);
    if (code.isEmpty || steps.isEmpty) return const SizedBox.shrink();

    final cur = steps[_step.clamp(0, steps.length - 1)];
    final activeLine = (cur['line'] as num?)?.toInt() ?? 0;
    final vars = Map<String, dynamic>.from(cur['vars'] ?? {});
    final stack = List<String>.from(cur['stack'] ?? []);
    final out = (cur['out'] ?? '').toString();
    final note = (cur['note'] ?? '').toString();

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              runSpacing: 8,
              spacing: 12,
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      widget.trace['title']?.toString() ?? 'Execution trace',
                      style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                    ),
                    Text('Step ${_step + 1} of ${steps.length}', style: const TextStyle(fontSize: 12, color: AppColors.textMuted)),
                  ],
                ),
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    OutlinedButton(
                      onPressed: _step > 0 ? () => setState(() => _step--) : null,
                      child: const Text('Prev'),
                    ),
                    const SizedBox(width: 6),
                    FilledButton(
                      onPressed: _step < steps.length - 1 ? () => setState(() => _step++) : null,
                      child: const Text('Next'),
                    ),
                    const SizedBox(width: 6),
                    TextButton(
                      onPressed: () => setState(() => _step = 0),
                      child: const Text('Reset'),
                    ),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 12),
            LayoutBuilder(
              builder: (context, constraints) {
                final wide = constraints.maxWidth >= 620;
                final codeWidget = Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  decoration: BoxDecoration(
                    color: AppColors.codeBg,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (int i = 0; i < code.length; i++)
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 3),
                            decoration: BoxDecoration(
                              color: i == activeLine ? const Color(0x556366F1) : Colors.transparent,
                              border: Border(
                                left: BorderSide(
                                  color: i == activeLine ? const Color(0xFF818CF8) : Colors.transparent,
                                  width: 3,
                                ),
                              ),
                            ),
                            child: Text(
                              '${(i + 1).toString().padLeft(2)}  ${code[i]}',
                              style: TextStyle(
                                fontFamily: 'monospace',
                                fontSize: 13,
                                color: i == activeLine ? Colors.white : AppColors.codeText,
                                fontWeight: i == activeLine ? FontWeight.w600 : FontWeight.normal,
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                );

                final stateWidget = Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Variables', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AppColors.textMuted)),
                    const SizedBox(height: 6),
                    Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: vars.entries
                          .map((e) => Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: AppColors.primarySoft,
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text('${e.key} = ${e.value}', style: const TextStyle(fontFamily: 'monospace', fontSize: 12, color: AppColors.primary)),
                              ))
                          .toList(),
                    ),
                    const SizedBox(height: 10),
                    const Text('Call stack', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AppColors.textMuted)),
                    const SizedBox(height: 4),
                    Text(stack.join('  →  '), style: const TextStyle(fontFamily: 'monospace', fontSize: 12, color: AppColors.textPrimary)),
                    if (out.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(color: AppColors.successSoft, borderRadius: BorderRadius.circular(6)),
                        child: Text('stdout: $out', style: const TextStyle(fontFamily: 'monospace', fontSize: 12, color: AppColors.success)),
                      ),
                    ],
                    const SizedBox(height: 10),
                    Text(note, style: const TextStyle(fontSize: 12.5, color: AppColors.textMuted, height: 1.4)),
                  ],
                );

                if (wide) {
                  return Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(flex: 12, child: codeWidget),
                      const SizedBox(width: 14),
                      Expanded(flex: 9, child: stateWidget),
                    ],
                  );
                }
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [codeWidget, const SizedBox(height: 12), stateWidget],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

class ActivityLogList extends StatelessWidget {
  final List<Map<String, dynamic>> traces;
  const ActivityLogList({super.key, required this.traces});

  @override
  Widget build(BuildContext context) {
    if (traces.isEmpty) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Text('No activity recorded yet.', style: TextStyle(color: AppColors.textMuted)),
        ),
      );
    }

    return Column(
      children: [
        for (int i = 0; i < traces.length; i++) _buildItem(i + 1, traces[i]),
      ],
    );
  }

  Widget _buildItem(int idx, Map<String, dynamic> item) {
    final agent = (item['agent_name'] ?? 'tutor').toString();
    final concept = (item['target_concept'] ?? 'general').toString();
    final mode = (item['mode'] ?? 'offline').toString();
    final latency = (item['latency_ms'] ?? 0).toString();
    final reason = (item['reason'] ?? '').toString();
    final rejected = item['rejected_original']?.toString();
    final ts = (item['created_at'] ?? '').toString();

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: rejected != null ? AppColors.warnSoft : AppColors.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: rejected != null ? AppColors.warnBorder : AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            spacing: 8,
            runSpacing: 4,
            children: [
              Text('$idx. $agent  ·  $concept', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
              Text('$mode · ${latency}ms', style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted)),
            ],
          ),
          const SizedBox(height: 4),
          Text(reason, style: const TextStyle(fontSize: 13, color: AppColors.textPrimary)),
          if (rejected != null) ...[
            const SizedBox(height: 4),
            Text('Rule override: $rejected', style: const TextStyle(fontSize: 12, color: AppColors.warn, fontWeight: FontWeight.w500)),
          ],
          if (ts.isNotEmpty) ...[
            const SizedBox(height: 4),
            Text(ts, style: const TextStyle(fontSize: 11, color: AppColors.textMuted)),
          ],
        ],
      ),
    );
  }
}

class AttendanceStrip extends StatelessWidget {
  final List<Map<String, dynamic>> records;
  const AttendanceStrip({super.key, required this.records});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 5,
          runSpacing: 5,
          children: records.map((r) {
            final st = (r['status'] ?? 'unmarked').toString();
            final day = (r['date'] ?? '').toString();
            final shortDay = day.length >= 2 ? day.substring(day.length - 2) : day;
            Color bg = AppColors.border;
            Color fg = AppColors.textMuted;
            if (st == 'present') {
              bg = const Color(0xFF16A34A);
              fg = Colors.white;
            } else if (st == 'absent') {
              bg = const Color(0xFFDC2626);
              fg = Colors.white;
            }
            return Tooltip(
              message: '$day: $st',
              child: Container(
                width: 26,
                height: 26,
                alignment: Alignment.center,
                decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(5)),
                child: Text(shortDay, style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: fg)),
              ),
            );
          }).toList(),
        ),
        const SizedBox(height: 4),
        const Text('Green: present · Red: absent · Gray: unmarked (14 days)', style: TextStyle(fontSize: 11.5, color: AppColors.textMuted)),
      ],
    );
  }
}

class SimpleBarRow extends StatelessWidget {
  final String label;
  final double value;
  final double maxValue;
  final String trailing;
  final Color color;

  const SimpleBarRow({
    super.key,
    required this.label,
    required this.value,
    required this.maxValue,
    required this.trailing,
    this.color = AppColors.primary,
  });

  @override
  Widget build(BuildContext context) {
    final ratio = maxValue <= 0 ? 0.0 : (value / maxValue).clamp(0.0, 1.0);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(child: Text(label, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500), overflow: TextOverflow.ellipsis)),
              Text(trailing, style: const TextStyle(fontSize: 12, color: AppColors.textMuted, fontWeight: FontWeight.w600)),
            ],
          ),
          const SizedBox(height: 4),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              value: ratio,
              minHeight: 8,
              backgroundColor: const Color(0xFFE2E8F0),
              valueColor: AlwaysStoppedAnimation<Color>(color),
            ),
          ),
        ],
      ),
    );
  }
}
