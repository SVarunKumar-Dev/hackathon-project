import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/core/errors/failure.dart';
import 'package:kaval_ai/core/errors/result.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_enums.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_reply.dart';
import 'package:kaval_ai/features/chat/presentation/pages/chat_page.dart';
import 'package:kaval_ai/features/chat/presentation/providers/chat_providers.dart';
import 'package:kaval_ai/features/chat/presentation/providers/speech_providers.dart';
import 'package:kaval_ai/features/chat/presentation/speech/speech_service.dart';

import '../../../helpers/fakes.dart';

void main() {
  late ScriptedRepository repo;
  late FakeSpeechService speech;

  Future<void> pump(WidgetTester tester, {bool voice = true}) async {
    repo = ScriptedRepository();
    speech = FakeSpeechService();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          chatRepositoryProvider.overrideWithValue(repo),
          speechServiceProvider.overrideWithValue(speech),
          usingFakeRepositoryProvider.overrideWithValue(false),
          // Voice tests below need the mic; the default (off) is tested
          // separately in 'voice is off by default'.
          voiceEnabledProvider.overrideWithValue(voice),
        ],
        child: const MaterialApp(home: ChatPage()),
      ),
    );
  }

  Future<void> typeAndSend(WidgetTester tester, String text) async {
    await tester.enterText(find.byKey(const Key('message-field')), text);
    await tester.pump();
    await tester.tap(find.byKey(const Key('send-button')));
    await tester.pump();
  }

  Future<void> answer(WidgetTester tester, Result<ChatReply> r) async {
    repo.complete(r);
    await tester.pump();
    await tester.pump();
  }

  testWidgets('voice is off by default: mic greyed out, says coming soon', (
    tester,
  ) async {
    speech = FakeSpeechService();
    // No voiceEnabledProvider override: this is what the shipped app does.
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          chatRepositoryProvider.overrideWithValue(ScriptedRepository()),
          speechServiceProvider.overrideWithValue(speech),
          usingFakeRepositoryProvider.overrideWithValue(false),
        ],
        child: const MaterialApp(home: ChatPage()),
      ),
    );
    final mic = find.byKey(const Key('mic-button'));
    expect(mic, findsOneWidget);
    expect(tester.widget<IconButton>(mic).onPressed, isNull);
    expect(find.byTooltip('Voice coming soon'), findsOneWidget);

    await tester.tap(mic, warnIfMissed: false);
    await tester.pump();
    expect(speech.listenedLocale, isNull);
    expect(find.byKey(const Key('language-chip')), findsNothing);
    // Typing still works.
    await tester.enterText(find.byKey(const Key('message-field')), 'hi');
    await tester.pump();
    final send = tester.widget<IconButton>(
      find.byKey(const Key('send-button')),
    );
    expect(send.onPressed, isNotNull);
  });

  testWidgets('empty state and disabled send', (tester) async {
    await pump(tester);
    expect(find.textContaining('Ask the demo bank assistant'), findsOneWidget);
    final send = tester.widget<IconButton>(
      find.byKey(const Key('send-button')),
    );
    expect(send.onPressed, isNull);
  });

  testWidgets('sending shows bubble, then masked text, badge and reply', (
    tester,
  ) async {
    await pump(tester);
    await typeAndSend(tester, 'my pan ABCDE1234F');
    expect(find.text('my pan ABCDE1234F'), findsOneWidget);
    expect(find.text('Sending…'), findsOneWidget);

    await answer(
      tester,
      Success(
        reply(
          masked: 'my pan [PAN]',
          entities: [MaskedEntity.pan],
          text: 'Got it',
        ),
      ),
    );
    expect(find.text('my pan ABCDE1234F'), findsNothing);
    expect(find.text('my pan [PAN]'), findsOneWidget);
    expect(find.text('Got it'), findsOneWidget);
    expect(find.byKey(const Key('badge-allow')), findsNWidgets(2));
    expect(find.text('What the AI received'), findsOneWidget);
  });

  testWidgets('user bubble shows what was masked, highlighted', (tester) async {
    await pump(tester);
    await typeAndSend(tester, 'my pan ABCDE1234F');
    // Not masked yet: no label while sending.
    expect(find.byKey(const Key('badge-masked')), findsNothing);

    await answer(
      tester,
      Success(reply(masked: 'my pan [PAN]', entities: [MaskedEntity.pan])),
    );
    // On the user's bubble and on the reply.
    expect(find.byKey(const Key('badge-masked')), findsNWidgets(2));
    expect(find.text('Masked: PAN'), findsNWidgets(2));
    final rich = tester.widget<Text>(find.byKey(const Key('masked-text')));
    final chip = (rich.textSpan! as TextSpan).children!
        .cast<TextSpan>()
        .singleWhere((s) => s.text == '[PAN]');
    expect(chip.style!.backgroundColor, isNotNull);
    expect(find.textContaining('ABCDE1234F'), findsNothing);
  });

  testWidgets('no Masked label when nothing was masked', (tester) async {
    await pump(tester);
    await typeAndSend(tester, 'hello');
    await answer(tester, Success(reply(masked: 'hello')));
    expect(find.byKey(const Key('badge-masked')), findsNothing);
    expect(find.byKey(const Key('masked-text')), findsNothing);
  });

  testWidgets('error then Retry keeps a single user bubble', (tester) async {
    await pump(tester);
    await typeAndSend(tester, 'hello');
    await answer(tester, const Err(ServiceUnavailableFailure()));
    expect(find.textContaining('503'), findsOneWidget);

    await tester.tap(find.text('Retry'));
    await tester.pump();
    expect(find.text('hello'), findsOneWidget);
    await answer(tester, Success(reply(masked: 'hello')));

    expect(find.text('hello'), findsOneWidget);
    expect(find.text('Retry'), findsNothing);
    expect(repo.calls, hasLength(2));
  });

  testWidgets('offline error is shown', (tester) async {
    await pump(tester);
    await typeAndSend(tester, 'hello');
    await answer(tester, offline);
    expect(find.textContaining('offline'), findsOneWidget);
  });

  testWidgets('switching customer clears chat', (tester) async {
    await pump(tester);
    await typeAndSend(tester, 'hello');
    await answer(tester, Success(reply()));
    expect(find.text('hello'), findsOneWidget);

    await tester.tap(find.byKey(const Key('customer-switcher')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Customer 2').last);
    await tester.pumpAndSettle();

    expect(find.text('hello'), findsNothing);
    expect(find.textContaining('Ask the demo bank assistant'), findsOneWidget);
  });

  testWidgets('voice: pick locale, transcript fills box, nothing auto-sent', (
    tester,
  ) async {
    await pump(tester);
    await tester.tap(find.byKey(const Key('mic-button')));
    await tester.pumpAndSettle();
    // Only Tamil, Hindi and English are offered.
    expect(find.textContaining('Tamil'), findsWidgets);
    expect(find.textContaining('Hindi'), findsWidgets);

    await tester.tap(find.byKey(const Key('locale-hi_IN')));
    await tester.pumpAndSettle();
    expect(speech.listenedLocale, 'hi_IN');

    speech.say('mera balance', isFinal: true);
    await tester.pump();
    final field = tester.widget<TextField>(
      find.byKey(const Key('message-field')),
    );
    expect(field.controller!.text, 'mera balance');
    expect(repo.calls, isEmpty);

    // User sends manually; it goes out as voice.
    await tester.tap(find.byKey(const Key('send-button')));
    await tester.pump();
    expect(repo.calls.single.mode, InputMode.voice);
    expect(repo.calls.single.message, 'mera balance');
  });

  testWidgets('voice: transcript is appended to typed text', (tester) async {
    await pump(tester);
    await tester.enterText(find.byKey(const Key('message-field')), 'hello');
    await tester.tap(find.byKey(const Key('mic-button')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('locale-en_IN')));
    await tester.pumpAndSettle();

    speech.say('what is', isFinal: false);
    await tester.pump();
    speech.say('what is my balance', isFinal: true);
    await tester.pump();
    final field = tester.widget<TextField>(
      find.byKey(const Key('message-field')),
    );
    expect(field.controller!.text, 'hello what is my balance');
  });

  testWidgets('voice: rewriting the transcript sends as text', (tester) async {
    await pump(tester);
    await tester.tap(find.byKey(const Key('mic-button')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('locale-en_IN')));
    await tester.pumpAndSettle();
    speech.say('mera balance', isFinal: true);
    await tester.pump();

    await typeAndSend(tester, 'show my loan status');
    expect(repo.calls.single.mode, InputMode.text);
  });

  testWidgets('input is capped at 1000 code points', (tester) async {
    await pump(tester);
    await tester.enterText(
      find.byKey(const Key('message-field')),
      'கா' * 600, // 1200 code points
    );
    await tester.pump();
    final field = tester.widget<TextField>(
      find.byKey(const Key('message-field')),
    );
    expect(field.controller!.text.runes.length, 1000);
    await tester.tap(find.byKey(const Key('send-button')));
    await tester.pump();
    expect(repo.calls, hasLength(1)); // never a silent no-op
  });

  testWidgets('microphone permission denied shows banner', (tester) async {
    await pump(tester);
    speech.init = SpeechInit.permissionDenied;
    await tester.tap(find.byKey(const Key('mic-button')));
    await tester.pumpAndSettle();
    expect(find.textContaining('permission denied'), findsOneWidget);

    await tester.tap(find.byTooltip('Dismiss'));
    await tester.pump();
    expect(find.byKey(const Key('issue-text')), findsNothing);
  });

  testWidgets('speech recognition unavailable shows banner', (tester) async {
    await pump(tester);
    speech.init = SpeechInit.unavailable;
    await tester.tap(find.byKey(const Key('mic-button')));
    await tester.pumpAndSettle();
    expect(find.textContaining('unavailable on this device'), findsOneWidget);
  });

  testWidgets('leaving the page stops requests and speech', (tester) async {
    await pump(tester);
    await tester.tap(find.byKey(const Key('mic-button')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('locale-en_IN')));
    await tester.pumpAndSettle();
    await typeAndSend(tester, 'hello');
    final signal = repo.signals.single!;

    await tester.pumpWidget(const SizedBox());
    expect(signal.isCancelled, isTrue);
    expect(speech.cancelCalls, 1);
  });
}
