import '../../../../core/errors/failure.dart';
import '../../domain/entities/chat_enums.dart';
import '../../domain/entities/chat_reply.dart';

enum MessageRole { user, assistant }

enum MessageStatus { sending, sent, failed }

/// A single bubble. Held in memory only; never persisted or logged.
class ChatMessage {
  const ChatMessage({
    required this.id,
    required this.role,
    required this.text,
    this.status = MessageStatus.sent,
    this.inputMode = InputMode.text,
    this.decision,
    this.failure,
    this.reply,
  });

  final String id;
  final MessageRole role;
  final String text;
  final MessageStatus status;
  final InputMode inputMode;
  final Decision? decision;
  final Failure? failure;

  /// Gateway details; set on assistant bubbles only.
  final ChatReply? reply;

  ChatMessage copyWith({
    String? text,
    MessageStatus? status,
    Decision? decision,
    Failure? failure,
    bool clearFailure = false,
  }) {
    return ChatMessage(
      id: id,
      role: role,
      text: text ?? this.text,
      status: status ?? this.status,
      inputMode: inputMode,
      decision: decision ?? this.decision,
      failure: clearFailure ? null : (failure ?? this.failure),
      reply: reply,
    );
  }
}

class ChatState {
  const ChatState({required this.customer, this.messages = const []});

  static const maxMessageLength = 1000;

  /// Length as the gateway counts it: Unicode code points, not UTF-16 units.
  /// (Tamil and Devanagari text can differ a lot between the two.)
  static int lengthOf(String text) => text.runes.length;

  final DemoCustomer customer;
  final List<ChatMessage> messages;

  bool get isSending => messages.any((m) => m.status == MessageStatus.sending);

  ChatState copyWith({DemoCustomer? customer, List<ChatMessage>? messages}) =>
      ChatState(
        customer: customer ?? this.customer,
        messages: messages ?? this.messages,
      );
}
