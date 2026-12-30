import 'package:material_ui/material_ui.dart';

import 'api_client.dart';
import 'screens/instructor_screen.dart';
import 'screens/student_screen.dart';
import 'screens/walkthrough_screen.dart';
import 'theme.dart';

void main() {
  runApp(const GapFinderApp());
}

class GapFinderApp extends StatelessWidget {
  final GapFinderApi? api;
  const GapFinderApp({super.key, this.api});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'GapFinder',
      debugShowCheckedModeBanner: false,
      theme: buildAppTheme(),
      home: AppShell(api: api ?? GapFinderApi()),
    );
  }
}

class AppShell extends StatefulWidget {
  final GapFinderApi api;
  const AppShell({super.key, required this.api});

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  int _index = 0;
  bool _offline = true;
  String _statusText = 'Offline';
  String? _studentLabel;

  @override
  void initState() {
    super.initState();
    _checkBackend();
  }

  Future<void> _checkBackend() async {
    try {
      final st = await widget.api.getStatus();
      if (!mounted) return;
      final configured = st['api_configured'] == true;
      setState(() {
        _offline = !configured;
        _statusText = configured ? 'Connected' : 'Offline';
      });
    } catch (_) {
      if (mounted) setState(() => _statusText = 'Offline');
    }
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      StudentScreen(
        api: widget.api,
        offline: _offline,
        onAuthChanged: (name) => setState(() => _studentLabel = name),
      ),
      InstructorScreen(api: widget.api),
      WalkthroughScreen(api: widget.api),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final isDesktop = constraints.maxWidth >= 840;

        if (isDesktop) {
          return Scaffold(
            body: Row(
              children: [
                NavigationRail(
                  selectedIndex: _index,
                  onDestinationSelected: (i) => setState(() => _index = i),
                  extended: constraints.maxWidth >= 1120,
                  backgroundColor: AppColors.surface,
                  leading: Padding(
                    padding: const EdgeInsets.symmetric(vertical: 18, horizontal: 8),
                    child: Text(
                      constraints.maxWidth >= 1120 ? 'GapFinder' : 'GF',
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: AppColors.primary),
                    ),
                  ),
                  trailing: Expanded(
                    child: Align(
                      alignment: Alignment.bottomCenter,
                      child: Padding(
                        padding: const EdgeInsets.only(bottom: 16),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Switch(
                              value: _offline,
                              onChanged: (v) => setState(() {
                                _offline = v;
                                _statusText = v ? 'Offline' : 'Connected';
                              }),
                            ),
                            Text(_statusText, style: const TextStyle(fontSize: 11, color: AppColors.textMuted)),
                          ],
                        ),
                      ),
                    ),
                  ),
                  destinations: const [
                    NavigationRailDestination(icon: Icon(Icons.school_outlined), selectedIcon: Icon(Icons.school), label: Text('Student')),
                    NavigationRailDestination(icon: Icon(Icons.analytics_outlined), selectedIcon: Icon(Icons.analytics), label: Text('Instructor')),
                    NavigationRailDestination(icon: Icon(Icons.route_outlined), selectedIcon: Icon(Icons.route), label: Text('Walkthrough')),
                  ],
                ),
                const VerticalDivider(width: 1),
                Expanded(child: IndexedStack(index: _index, children: pages)),
              ],
            ),
          );
        }

        // Mobile / narrow browser layout
        return Scaffold(
          appBar: AppBar(
            title: Text(
              _studentLabel != null && _index == 0 ? 'GapFinder · $_studentLabel' : 'GapFinder',
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
            ),
            actions: [
              Row(
                children: [
                  Text(_offline ? 'Offline' : 'Live', style: const TextStyle(fontSize: 12, color: AppColors.textMuted)),
                  Switch(
                    value: _offline,
                    onChanged: (v) => setState(() {
                      _offline = v;
                      _statusText = v ? 'Offline' : 'Connected';
                    }),
                  ),
                ],
              ),
            ],
            bottom: const PreferredSize(preferredSize: Size.fromHeight(1), child: Divider()),
          ),
          body: IndexedStack(index: _index, children: pages),
          bottomNavigationBar: NavigationBar(
            selectedIndex: _index,
            onDestinationSelected: (i) => setState(() => _index = i),
            destinations: const [
              NavigationDestination(icon: Icon(Icons.school_outlined), selectedIcon: Icon(Icons.school), label: 'Student'),
              NavigationDestination(icon: Icon(Icons.analytics_outlined), selectedIcon: Icon(Icons.analytics), label: 'Instructor'),
              NavigationDestination(icon: Icon(Icons.route_outlined), selectedIcon: Icon(Icons.route), label: 'Walkthrough'),
            ],
          ),
        );
      },
    );
  }
}
