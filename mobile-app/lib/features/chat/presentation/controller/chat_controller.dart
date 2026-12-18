import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/errors/failure.dart';
import '../../../../core/errors/result.dart';
import '../../domain/entities/cancel_signal.dart';
import '../../domain/entities/chat_enums.dart';
import '../providers/chat_providers.dart';
import 'chat_history_codec.dart';
import 'chat_state.dart';

class ChatController extends Notifier<ChatState> {
  CancelSignal? _inFlight;
  int _generation = 0;
  int _nextId = 0;

  /// Serialises history writes so an older snapshot never overwrites a newer one.
  Future<void> _saving = Future.value();

  @override
  ChatState build() {
    ref.onDispose(() {
      _generation++;
      _inFlight?.cancel();
    });
    const initial = DemoCustomer.customer1;
    _loadHistory(initial, _generation);
    return const ChatState(customer: initial);
  }

  /// Puts the stored history for [customer] before any messages sent while it
  /// was loading. Storage errors give an empty history; they never reach the UI.
  Future<void> _loadHistory(DemoCustomer customer, int generation) async {
    List<ChatMessage> history;
    try {
      final serialized = await ref
          .read(chatHistoryRepositoryProvider)
          .read(customer);
      history = ChatHistoryCodec.decode(serialized);
    } on Object {
      history = const [];
    }
    if (!ref.mounted || generation != _generation || history.isEmpty) return;
    state = state.copyWith(messages: [...history, ...state.messages]);
  }

  void _saveHistory() {
    final customer = state.customer;
    final serialized = ChatHistoryCodec.encode(state.messages);
    final store = ref.read(chatHistoryRepositoryProvider);
    _saving = _saving.then((_) async {
      try {
        await store.write(customer, serialized);
      } on Object {
        // History is best effort; the chat keeps working without it.
      }
    });
  }

  /// Validates and sends [raw]. Returns false (and does nothing) if the text is
  /// empty after trimming, longer than 1000 code points, or a send is running.
  bool send(String raw, {InputMode inputMode = InputMode.text}) {
    final text = raw.trim();
    if (text.isEmpty ||
        ChatState.lengthOf(text) > ChatState.maxMessageLength ||
        state.isSending) {
      return false;
    }
    final message = ChatMessage(
      id: 'm${_nextId++}',
      role: MessageRole.user,
      text: text,
      status: MessageStatus.sending,
      inputMode: inputMode,
    );
    state = state.copyWith(messages: [...state.messages, message]);
    _dispatch(message.id);
    return true;
  }

  /// Re-sends a failed bubble in place: same id, so no duplicate is created.
  bool retry(String id) {
    if (state.isSending) return false;
    final index = state.messages.indexWhere((m) => m.id == id);
    final target = index < 0 ? null : state.messages[index];
    if (target == null ||
        target.status != MessageStatus.failed ||
        target.failure?.isRetryable == false) {
      return false;
    }
    _replace(
      id,
      (m) => m.copyWith(status: MessageStatus.sending, clearFailure: true),
    );
    _dispatch(id);
    return true;
  }

  /// Switches demo customer, cancelling any request and clearing the chat,
  /// then shows that customer's own stored history.
  void switchCustomer(DemoCustomer customer) {
    if (customer == state.customer) return;
    _generation++;
    _inFlight?.cancel();
    _inFlight = null;
    state = ChatState(customer: customer);
    _loadHistory(customer, _generation);
  }

  Future<void> _dispatch(String id) async {
    final message = state.messages.firstWhere((m) => m.id == id);
    final generation = _generation;
    final cancel = CancelSignal();
    _inFlight = cancel;

    final result = await ref
        .read(chatRepositoryProvider)
        .sendMessage(
          customer: state.customer,
          message: message.text,
          inputMode: message.inputMode,
          cancel: cancel,
        );

    // Stale: customer switched, disposed, or cancelled.
    if (!ref.mounted || generation != _generation) return;
    if (identical(_inFlight, cancel)) _inFlight = null;

    switch (result) {
      case Success(:final value):
        _replace(
          id,
          (m) => m.copyWith(
            text: value.maskedMessage,
            status: MessageStatus.sent,
            decision: value.decision,
            maskedEntities: value.maskedEntities,
          ),
        );
        state = state.copyWith(
          messages: [
            ...state.messages,
            ChatMessage(
              id: 'm${_nextId++}',
              role: MessageRole.assistant,
              text: value.reply,
              decision: value.decision,
              reply: value,
            ),
          ],
        );
        _saveHistory();
      case Err(:final failure):
        if (failure is CancelledFailure) return;
        _replace(
          id,
          (m) => m.copyWith(status: MessageStatus.failed, failure: failure),
        );
    }
  }

  void _replace(String id, ChatMessage Function(ChatMessage) update) {
    state = state.copyWith(
      messages: [for (final m in state.messages) m.id == id ? update(m) : m],
    );
  }
}
