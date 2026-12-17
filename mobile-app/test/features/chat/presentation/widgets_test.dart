import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/core/errors/failure.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_enums.dart';
import 'package:kaval_ai/features/chat/presentation/controller/chat_state.dart';
import 'package:kaval_ai/features/chat/presentation/widgets/decision_badge.dart';
import 'package:kaval_ai/features/chat/presentation/widgets/message_bubble.dart';

import '../../../helpers/fakes.dart';

Widget _wrap(Widget child) => MaterialApp(
  home: Scaffold(body: SingleChildScrollView(child: child)),
);

void main() {
  group('DecisionBadge', () {
    for (final (decision, label) in [
      (Decision.allow, 'Allowed'),
      (Decision.block, 'Blocked'),
      (Decision.review, 'Review'),
    ]) {
      testWidgets('shows $label for ${decision.name}', (tester) async {
        await tester.pumpWidget(_wrap(DecisionBadge(decision: decision)));
        expect(find.byKey(Key('badge-${decision.name}')), findsOneWidget);
        expect(find.text(label), findsOneWidget);
      });
    }
  });

  group('MessageBubble failures', () {
    final cases = <(Failure, String)>[
      (const OfflineFailure(), 'offline'),
      (const TimeoutFailure(), 'timed out'),
      (const ServiceUnavailableFailure(), '503'),
      (const UnknownFailure(500), 'Something went wrong (500)'),
    ];
    for (final (failure, fragment) in cases) {
      testWidgets('${failure.runtimeType} shows message and Retry', (
        tester,
      ) async {
        var retried = 0;
        await tester.pumpWidget(
          _wrap(
            MessageBubble(
              message: ChatMessage(
                id: 'a',
                role: MessageRole.user,
                text: 'hello',
                status: MessageStatus.failed,
                failure: failure,
              ),
              onRetry: () => retried++,
            ),
          ),
        );
        expect(find.text('hello'), findsOneWidget);
        expect(
          find.descendant(
            of: find.byKey(const Key('failure-text')),
            matching: find.textContaining(fragment, findRichText: true),
          ),
          findsOneWidget,
        );
        await tester.tap(find.text('Retry'));
        expect(retried, 1);
      });
    }

    // Sending the same request again cannot fix these, so no Retry is offered.
    final permanent = <(Failure, String)>[
      (const UnauthorizedFailure(), '401'),
      (const ForbiddenFailure(), '403'),
      (const ValidationFailure('Invalid request: message'), '422'),
    ];
    for (final (failure, fragment) in permanent) {
      testWidgets('${failure.runtimeType} shows message without Retry', (
        tester,
      ) async {
        await tester.pumpWidget(
          _wrap(
            MessageBubble(
              message: ChatMessage(
                id: 'a',
                role: MessageRole.user,
                text: 'hello',
                status: MessageStatus.failed,
                failure: failure,
              ),
              onRetry: () {},
            ),
          ),
        );
        expect(find.textContaining(fragment), findsOneWidget);
        expect(find.text('Retry'), findsNothing);
      });
    }

    testWidgets('422 shows the gateway message', (tester) async {
      await tester.pumpWidget(
        _wrap(
          const MessageBubble(
            message: ChatMessage(
              id: 'a',
              role: MessageRole.user,
              text: 'hello',
              status: MessageStatus.failed,
              failure: ValidationFailure('Invalid request: message'),
            ),
          ),
        ),
      );
      expect(find.textContaining('Invalid request: message'), findsOneWidget);
    });
  });

  testWidgets('sending bubble shows progress and no Retry', (tester) async {
    await tester.pumpWidget(
      _wrap(
        const MessageBubble(
          message: ChatMessage(
            id: 'a',
            role: MessageRole.user,
            text: 'hi',
            status: MessageStatus.sending,
          ),
        ),
      ),
    );
    expect(find.text('Sending…'), findsOneWidget);
    expect(find.text('Retry'), findsNothing);
  });

  testWidgets('assistant bubble: badge + expandable received panel', (
    tester,
  ) async {
    final r = reply(
      masked: 'my pan [PAN]',
      decision: Decision.block,
      reason: ReasonCode.promptInjection,
      entities: [MaskedEntity.pan],
    );
    await tester.pumpWidget(
      _wrap(
        MessageBubble(
          message: ChatMessage(
            id: 'b',
            role: MessageRole.assistant,
            text: 'no',
            decision: Decision.block,
            reply: r,
          ),
        ),
      ),
    );
    expect(find.byKey(const Key('badge-block')), findsOneWidget);
    expect(find.text('What the AI received'), findsOneWidget);
    expect(find.textContaining('PROMPT_INJECTION'), findsNothing);

    await tester.tap(find.text('What the AI received'));
    await tester.pumpAndSettle();

    expect(find.textContaining('my pan [PAN]'), findsOneWidget);
    expect(find.textContaining('PAN', findRichText: true), findsWidgets);
    expect(find.textContaining('PROMPT_INJECTION'), findsOneWidget);
    expect(find.textContaining('7 ms'), findsOneWidget);
  });

  testWidgets('received panel shows None for empty fields', (tester) async {
    await tester.pumpWidget(
      _wrap(
        MessageBubble(
          message: ChatMessage(
            id: 'b',
            role: MessageRole.assistant,
            text: 'ok',
            reply: reply(),
          ),
        ),
      ),
    );
    await tester.tap(find.text('What the AI received'));
    await tester.pumpAndSettle();
    expect(find.textContaining('maskedEntities: None'), findsOneWidget);
    expect(find.textContaining('reasonCode: None'), findsOneWidget);
  });
}
