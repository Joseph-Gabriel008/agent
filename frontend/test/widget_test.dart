import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:gapfinder_app/main.dart';
import 'package:gapfinder_app/widgets/shared_widgets.dart';

void main() {
  testWidgets('Desktop layout renders NavigationRail and Sign in', (tester) async {
    tester.view.physicalSize = const Size(1280, 800);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);

    await tester.pumpWidget(const GapFinderApp());
    expect(find.byType(NavigationRail), findsOneWidget);
    expect(find.text('GapFinder'), findsWidgets);
    expect(find.text('Sign in'), findsWidgets);
  });

  testWidgets('Mobile layout renders bottom NavigationBar', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);

    await tester.pumpWidget(const GapFinderApp());
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.text('Student'), findsOneWidget);
    expect(find.text('Instructor'), findsOneWidget);
    expect(find.text('Walkthrough'), findsOneWidget);
  });

  testWidgets('PrerequisiteChain and CodeTraceStepper step interactively', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: Column(
              children: [
                const PrerequisiteChain(
                  mastery: [
                    {'concept_id': 'variables', 'status': 'mastered', 'best_score': 5},
                    {'concept_id': 'functions', 'status': 'weak', 'best_score': 2},
                  ],
                  focusConcept: 'functions',
                ),
                const CodeTraceStepper(
                  trace: {
                    'title': 'Sample trace',
                    'code': ['x = 1', 'y = x + 2'],
                    'steps': [
                      {'line': 0, 'vars': {'x': '1'}, 'stack': ['<module>'], 'out': '', 'note': 'Step 1'},
                      {'line': 1, 'vars': {'x': '1', 'y': '3'}, 'stack': ['<module>'], 'out': '3', 'note': 'Step 2'},
                    ],
                  },
                ),
              ],
            ),
          ),
        ),
      ),
    );
    expect(find.text('Variables'), findsWidgets);
    expect(find.text('Mastered · 5/5'), findsOneWidget);
    expect(find.text('Step 1 of 2'), findsOneWidget);
    await tester.tap(find.text('Next'));
    await tester.pump();
    expect(find.text('Step 2 of 2'), findsOneWidget);
    expect(find.text('stdout: 3'), findsOneWidget);
  });
}
