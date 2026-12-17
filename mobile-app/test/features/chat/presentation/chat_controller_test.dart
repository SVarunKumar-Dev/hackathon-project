import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/core/errors/failure.dart';
import 'package:kaval_ai/core/errors/result.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_enums.dart';
import 'package:kaval_ai/features/chat/presentation/controller/chat_state.dart';
import 'package:kaval_ai/features/chat/presentation/providers/chat_providers.dart';

import '../../../helpers/fakes.dart';

void main() {
  late ScriptedRepository repo;
  late ProviderContainer container;

  ChatState read() => container.read(chatControllerProvider);
  dynamic notifier() => container.read(chatControllerProvider.notifier);

  setUp(() {
    repo = ScriptedRepository();
    container = ProviderContainer(
      overrides: [chatRepositoryProvider.overrideWithValue(repo)],
    );
    container.listen(chatControllerProvider, (_, _) {});
  });
  tearDown(() => container.dispose());

  test(
    'success replaces user text with maskedMessage and adds reply',
    () async {
      expect(notifier().send('  call 9876543210  '), isTrue);
      expect(read().messages.single.status, MessageStatus.sending);
      expect(read().messages.single.text, 'call 9876543210');
      expect(repo.calls.single.message, 'call 9876543210');

      repo.complete(
        Success(
          reply(
            masked: 'call [PHONE]',
            decision: Decision.review,
            entities: [MaskedEntity.phone],
          ),
        ),
      );
      await Future<void>.delayed(Duration.zero);

      final m = read().messages;
      expect(m, hasLength(2));
      expect(m[0].text, 'call [PHONE]');
      expect(m[0].status, MessageStatus.sent);
      expect(m[0].decision, Decision.review);
      expect(m[1].role, MessageRole.assistant);
      expect(m[1].reply?.maskedEntities, [MaskedEntity.phone]);
    },
  );

  test('passes inputMode through', () {
    notifier().send('hello', inputMode: InputMode.voice);
    expect(repo.calls.single.mode, InputMode.voice);
  });

  test('rejects empty, whitespace and over-length messages', () {
    expect(notifier().send(''), isFalse);
    expect(notifier().send('   \n '), isFalse);
    expect(notifier().send('a' * 1001), isFalse);
    expect(notifier().send('a' * 1000), isTrue);
    expect(repo.calls, hasLength(1));
  });

  test('ignores a second send while one is in flight', () {
    expect(notifier().send('one'), isTrue);
    expect(notifier().send('two'), isFalse);
    expect(repo.calls, hasLength(1));
  });

  test(
    'failure marks bubble failed; retry reuses it without duplicates',
    () async {
      notifier().send('balance?');
      repo.complete(const Err(TimeoutFailure()));
      await Future<void>.delayed(Duration.zero);

      var m = read().messages.single;
      expect(m.status, MessageStatus.failed);
      expect(m.failure, isA<TimeoutFailure>());

      final id = m.id;
      expect(notifier().retry(id), isTrue);
      expect(read().messages.single.status, MessageStatus.sending);
      expect(read().messages.single.failure, isNull);

      repo.complete(Success(reply(masked: 'balance?')));
      await Future<void>.delayed(Duration.zero);

      final all = read().messages;
      expect(all.where((x) => x.role == MessageRole.user), hasLength(1));
      expect(all.first.id, id);
      expect(all.first.status, MessageStatus.sent);
      expect(repo.calls.map((c) => c.message), ['balance?', 'balance?']);
    },
  );

  test('Tamil/Hindi length is counted in code points, like the gateway', () {
    // 'கா' is 2 code points; 500 of them = 1000 code points = allowed.
    expect(notifier().send('கா' * 500), isTrue);
    container.invalidate(chatControllerProvider);
    container.read(chatControllerProvider);
    expect(notifier().send('கா' * 500 + 'x'), isFalse);
    // Emoji: 1 code point but 2 UTF-16 units; 1000 of them is still allowed.
    container.invalidate(chatControllerProvider);
    container.read(chatControllerProvider);
    expect(notifier().send('😀' * 1000), isTrue);
  });

  test('retry is refused for 401, 403 and 422', () async {
    for (final f in <Failure>[
      const UnauthorizedFailure(),
      const ForbiddenFailure(),
      const ValidationFailure(),
    ]) {
      container.invalidate(chatControllerProvider);
      container.read(chatControllerProvider);
      notifier().send('hi');
      repo.complete(Err(f));
      await Future<void>.delayed(Duration.zero);
      expect(notifier().retry(read().messages.single.id), isFalse);
      expect(repo.pending, 0);
    }
  });

  test('retry is a no-op for non-failed or unknown bubbles', () {
    notifier().send('x');
    expect(notifier().retry(read().messages.single.id), isFalse);
    expect(notifier().retry('nope'), isFalse);
  });

  test('each failure type is stored on the bubble', () async {
    for (final f in <Failure>[
      const OfflineFailure(),
      const UnauthorizedFailure(),
      const ForbiddenFailure(),
      const ValidationFailure(),
      const ServiceUnavailableFailure(),
    ]) {
      container.invalidate(chatControllerProvider);
      container.read(chatControllerProvider);
      notifier().send('hi');
      repo.complete(Err(f));
      await Future<void>.delayed(Duration.zero);
      expect(read().messages.single.failure.runtimeType, f.runtimeType);
    }
  });

  test(
    'switching customer clears chat, cancels request, drops late reply',
    () async {
      notifier().send('hello');
      final signal = repo.signals.single!;
      expect(signal.isCancelled, isFalse);

      notifier().switchCustomer(DemoCustomer.customer2);
      expect(signal.isCancelled, isTrue);
      expect(read().messages, isEmpty);
      expect(read().customer, DemoCustomer.customer2);

      repo.complete(Success(reply()));
      await Future<void>.delayed(Duration.zero);
      expect(read().messages, isEmpty);

      notifier().send('again');
      expect(repo.calls.last.customer, DemoCustomer.customer2);
    },
  );

  test('disposing the controller cancels the in-flight request', () async {
    notifier().send('hello');
    final signal = repo.signals.single!;
    container.dispose();
    expect(signal.isCancelled, isTrue);
    repo.complete(Success(reply())); // must not throw after dispose
    await Future<void>.delayed(Duration.zero);
  });
}
