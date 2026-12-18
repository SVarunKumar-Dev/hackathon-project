import 'dart:async';
import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/core/config/app_config.dart';
import 'package:kaval_ai/core/errors/failure.dart';
import 'package:kaval_ai/core/errors/result.dart';
import 'package:kaval_ai/features/chat/data/repositories/chat_history_repository_impl.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_enums.dart';
import 'package:kaval_ai/features/chat/domain/repositories/chat_history_repository.dart';
import 'package:kaval_ai/features/chat/presentation/controller/chat_history_codec.dart';
import 'package:kaval_ai/features/chat/presentation/controller/chat_state.dart';
import 'package:kaval_ai/features/chat/presentation/providers/chat_providers.dart';

import '../../../helpers/fakes.dart';

/// Records every write; can be told to fail.
class RecordingHistory implements ChatHistoryRepository {
  final data = <DemoCustomer, String>{};
  final writes = <(DemoCustomer, String)>[];
  bool failReads = false;
  bool failWrites = false;
  Completer<void>? readGate;

  @override
  Future<String?> read(DemoCustomer customer) async {
    if (readGate != null) await readGate!.future;
    if (failReads) throw StateError('keystore unavailable');
    return data[customer];
  }

  @override
  Future<void> write(DemoCustomer customer, String serialized) async {
    if (failWrites) throw StateError('disk full');
    writes.add((customer, serialized));
    data[customer] = serialized;
  }
}

Future<void> settle() => Future<void>.delayed(Duration.zero);

void main() {
  late ScriptedRepository repo;
  late RecordingHistory history;
  late ProviderContainer container;

  ProviderContainer makeContainer() {
    final c = ProviderContainer(
      overrides: [
        chatRepositoryProvider.overrideWithValue(repo),
        chatHistoryRepositoryProvider.overrideWithValue(history),
      ],
    );
    c.listen(chatControllerProvider, (_, _) {});
    return c;
  }

  ChatState read() => container.read(chatControllerProvider);
  dynamic notifier() => container.read(chatControllerProvider.notifier);

  setUp(() {
    repo = ScriptedRepository();
    history = RecordingHistory();
    container = makeContainer();
  });
  tearDown(() => container.dispose());

  Future<void> answer(
    String sent, {
    String masked = 'masked',
    String text = 'reply',
  }) async {
    notifier().send(sent);
    repo.complete(Success(reply(masked: masked, text: text)));
    await settle();
    await settle();
  }

  test('answered chat is saved and restored after an app restart', () async {
    await answer(
      'en balance evvalavu?',
      masked: 'en balance evvalavu?',
      text: 'Rs. 24,500.50',
    );

    container.dispose(); // app closed
    container = makeContainer(); // app reopened
    await settle();

    final m = read().messages;
    expect(m.map((e) => e.text), ['en balance evvalavu?', 'Rs. 24,500.50']);
    expect(m.every((e) => e.status == MessageStatus.sent), isTrue);
    expect(m[1].reply?.reply, 'Rs. 24,500.50');
    expect(m[1].decision, Decision.allow);
  });

  test('raw text of a sending or failed message is never stored', () async {
    notifier().send('Mera Aadhaar 1234 5678 9012 hai');
    repo.complete(const Err(ServiceUnavailableFailure()));
    await settle();
    expect(read().messages.single.status, MessageStatus.failed);

    // A later answered message triggers a save; the failed raw one is left out.
    await answer('hello', masked: 'hello');
    final stored = history.data[DemoCustomer.customer1]!;
    expect(stored, isNot(contains('1234')));
    expect(ChatHistoryCodec.decode(stored).map((m) => m.text), [
      'hello',
      'reply',
    ]);
  });

  test('only the gateway-masked text is stored for user bubbles', () async {
    await answer('call 9876543210', masked: 'call [PHONE]');
    final stored = history.data[DemoCustomer.customer1]!;
    expect(stored, contains('call [PHONE]'));
    expect(stored, isNot(contains('9876543210')));
  });

  test('each customer has a separate history', () async {
    await answer('c1 question', masked: 'c1 question', text: 'c1 answer');

    notifier().switchCustomer(DemoCustomer.customer2);
    expect(read().messages, isEmpty);
    await settle();
    expect(read().messages, isEmpty);

    await answer('c2 question', masked: 'c2 question', text: 'c2 answer');
    expect(read().messages.map((m) => m.text), ['c2 question', 'c2 answer']);

    notifier().switchCustomer(DemoCustomer.customer1);
    await settle();
    expect(read().messages.map((m) => m.text), ['c1 question', 'c1 answer']);
    expect(history.data[DemoCustomer.customer1], isNot(contains('c2')));
    expect(history.data[DemoCustomer.customer2], isNot(contains('c1')));
  });

  test(
    'a message sent while history is loading is kept after the history',
    () async {
      history.data[DemoCustomer.customer1] = ChatHistoryCodec.encode([
        const ChatMessage(id: 'x', role: MessageRole.user, text: 'old'),
      ]);
      history.readGate = Completer<void>();
      container.dispose();
      container = makeContainer();

      notifier().send('new');
      history.readGate!.complete();
      await settle();
      expect(read().messages.map((m) => m.text), ['old', 'new']);
      // Ids stay unique: restored ones are renamed.
      final ids = read().messages.map((m) => m.id).toSet();
      expect(ids, hasLength(2));
    },
  );

  test('a late history load for the previous customer is ignored', () async {
    history.data[DemoCustomer.customer1] = ChatHistoryCodec.encode([
      const ChatMessage(id: 'x', role: MessageRole.user, text: 'c1 old'),
    ]);
    history.readGate = Completer<void>();
    container.dispose();
    container = makeContainer();

    notifier().switchCustomer(DemoCustomer.customer2);
    history.readGate!.complete();
    await settle();
    expect(read().customer, DemoCustomer.customer2);
    expect(read().messages, isEmpty);
  });

  test('storage errors never break the chat', () async {
    history.failReads = true;
    history.failWrites = true;
    container.dispose();
    container = makeContainer();
    await settle();
    expect(read().messages, isEmpty);

    await answer('hello', masked: 'hello');
    expect(read().messages, hasLength(2));
  });

  test('real gateway mode uses encrypted storage, others use memory', () {
    ChatHistoryRepository forMode(BackendMode mode) {
      final c = ProviderContainer(
        overrides: [backendModeProvider.overrideWithValue(mode)],
      );
      addTearDown(c.dispose);
      return c.read(chatHistoryRepositoryProvider);
    }

    expect(forMode(BackendMode.gateway), isA<SecureChatHistoryRepository>());
    expect(forMode(BackendMode.fake), isA<InMemoryChatHistoryRepository>());
  });

  group('codec', () {
    ChatMessage sent(int i) => ChatMessage(
      id: 'm$i',
      role: i.isEven ? MessageRole.user : MessageRole.assistant,
      text: 'message $i',
    );

    test('keeps only the last 200 messages', () {
      final all = [for (var i = 0; i < 250; i++) sent(i)];
      final decoded = ChatHistoryCodec.decode(ChatHistoryCodec.encode(all));
      expect(decoded, hasLength(ChatHistoryCodec.maxMessages));
      expect(decoded.first.text, 'message 50');
      expect(decoded.last.text, 'message 249');
    });

    test('round-trips the reply details shown in "What the AI received"', () {
      final r = reply(
        masked: 'Mera Aadhaar [AADHAAR] hai',
        decision: Decision.block,
        reason: ReasonCode.promptInjection,
        entities: [MaskedEntity.aadhaar, MaskedEntity.phone],
        text: 'நன்றி',
      );
      final decoded = ChatHistoryCodec.decode(
        ChatHistoryCodec.encode([
          ChatMessage(
            id: 'a',
            role: MessageRole.assistant,
            text: 'நன்றி',
            decision: Decision.block,
            reply: r,
            inputMode: InputMode.voice,
          ),
        ]),
      ).single;
      expect(decoded.text, 'நன்றி');
      expect(decoded.inputMode, InputMode.voice);
      expect(decoded.reply!.reasonCode, ReasonCode.promptInjection);
      expect(decoded.reply!.maskedEntities, [
        MaskedEntity.aadhaar,
        MaskedEntity.phone,
      ]);
      expect(decoded.reply!.maskedMessage, 'Mera Aadhaar [AADHAAR] hai');
    });

    test('keeps the Masked label of a user bubble after a restart', () {
      final decoded = ChatHistoryCodec.decode(
        ChatHistoryCodec.encode([
          const ChatMessage(
            id: 'u',
            role: MessageRole.user,
            text: 'my pan [PAN]',
            decision: Decision.allow,
            maskedEntities: [MaskedEntity.pan],
          ),
        ]),
      ).single;
      expect(decoded.maskedEntities, [MaskedEntity.pan]);
    });

    test('corrupted, empty or unknown-version data gives an empty history', () {
      for (final bad in [
        null,
        '',
        'not json',
        '[]',
        '{"v":99,"messages":[]}',
        '{"v":1,"messages":"x"}',
      ]) {
        expect(ChatHistoryCodec.decode(bad), isEmpty, reason: '$bad');
      }
    });

    test('one bad entry is skipped, the rest is kept', () {
      final good =
          jsonDecode(ChatHistoryCodec.encode([sent(0), sent(1)])) as Map;
      final messages = [...(good['messages'] as List)];
      messages.insert(1, {'role': 'alien', 'text': 5});
      final decoded = ChatHistoryCodec.decode(
        jsonEncode({'v': 1, 'messages': messages}),
      );
      expect(decoded.map((m) => m.text), ['message 0', 'message 1']);
    });
  });
}
