import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/app/app.dart';
import 'package:kaval_ai/core/config/app_config.dart';
import 'package:kaval_ai/features/chat/presentation/providers/chat_providers.dart';

void main() {
  testWidgets('without config the app shows a setup error, not fake replies', (
    tester,
  ) async {
    // Tests run without --dart-define, like a build with a missing env file.
    await tester.pumpWidget(const ProviderScope(child: KavalApp()));
    expect(find.byKey(const Key('config-missing')), findsOneWidget);
    expect(find.textContaining('BASE_URL'), findsOneWidget);
    expect(find.byKey(const Key('message-field')), findsNothing);
  });

  testWidgets('USE_FAKE_REPO mode boots the chat with the demo banner', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [backendModeProvider.overrideWithValue(BackendMode.fake)],
        child: const KavalApp(),
      ),
    );
    expect(find.byKey(const Key('message-field')), findsOneWidget);
    expect(find.byKey(const Key('fake-banner')), findsOneWidget);
  });

  test('the real repository is not autoDispose (no Dio close mid-request)', () {
    // An autoDispose provider that is only read can be disposed while a
    // request is in flight, which force-closes Dio. Guard against regressions.
    expect(chatRepositoryProvider.isAutoDispose, isFalse);
  });
}
