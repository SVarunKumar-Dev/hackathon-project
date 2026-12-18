import 'dart:convert';

import '../../domain/entities/chat_enums.dart';
import '../../domain/entities/chat_reply.dart';
import 'chat_state.dart';

/// Converts chat history to and from JSON for on-device storage.
///
/// Only messages the gateway has answered are stored (status `sent`). Those
/// user bubbles already show the masked text from the gateway. Sending or
/// failed bubbles still hold the raw text (which may contain an Aadhaar, PAN
/// or phone number), so they are never written to the device.
abstract final class ChatHistoryCodec {
  static const version = 1;
  static const maxMessages = 200;

  static String encode(List<ChatMessage> messages) {
    final kept = messages
        .where((m) => m.status == MessageStatus.sent)
        .toList(growable: false);
    final tail = kept.length > maxMessages
        ? kept.sublist(kept.length - maxMessages)
        : kept;
    return jsonEncode({
      'v': version,
      'messages': [for (final m in tail) _message(m)],
    });
  }

  /// Unreadable, corrupted or unknown-version data gives an empty history.
  /// Stored ids are replaced with `h0`, `h1`, ... so they never collide with
  /// ids of new messages.
  static List<ChatMessage> decode(String? serialized) {
    if (serialized == null || serialized.isEmpty) return const [];
    try {
      final root = jsonDecode(serialized);
      if (root is! Map || root['v'] != version || root['messages'] is! List) {
        return const [];
      }
      final out = <ChatMessage>[];
      for (final raw in root['messages'] as List) {
        final m = _parse(raw, 'h${out.length}');
        if (m != null) out.add(m);
      }
      return out.length > maxMessages
          ? out.sublist(out.length - maxMessages)
          : out;
    } on Object {
      return const [];
    }
  }

  static Map<String, Object?> _message(ChatMessage m) => {
    'role': m.role.name,
    'text': m.text,
    'inputMode': m.inputMode.name,
    'decision': m.decision?.name,
    if (m.maskedEntities.isNotEmpty)
      'maskedEntities': [for (final e in m.maskedEntities) e.wire],
    if (m.reply != null) 'reply': _reply(m.reply!),
  };

  static Map<String, Object?> _reply(ChatReply r) => {
    'requestId': r.requestId,
    'decision': r.decision.name,
    'reasonCode': r.reasonCode?.wire,
    'maskedMessage': r.maskedMessage,
    'maskedEntities': [for (final e in r.maskedEntities) e.wire],
    'reply': r.reply,
    'gatewayLatencyMs': r.gatewayLatencyMs,
    'llmMode': r.llmMode,
  };

  /// One bad entry is skipped; it does not drop the rest of the history.
  static ChatMessage? _parse(Object? raw, String id) {
    try {
      final m = raw as Map;
      final decision = m['decision'] as String?;
      final reply = m['reply'];
      final masked = m['maskedEntities'] as List?;
      return ChatMessage(
        id: id,
        role: MessageRole.values.byName(m['role'] as String),
        text: m['text'] as String,
        status: MessageStatus.sent,
        inputMode: InputMode.values.byName(m['inputMode'] as String),
        decision: decision == null ? null : Decision.parse(decision),
        reply: reply == null ? null : _parseReply(reply as Map),
        maskedEntities: masked == null
            ? const []
            : [for (final e in masked) MaskedEntity.parse(e as String)],
      );
    } on Object {
      return null;
    }
  }

  static ChatReply _parseReply(Map r) {
    final reason = r['reasonCode'] as String?;
    return ChatReply(
      requestId: r['requestId'] as String,
      decision: Decision.parse(r['decision'] as String),
      reasonCode: reason == null ? null : ReasonCode.parse(reason),
      maskedMessage: r['maskedMessage'] as String,
      maskedEntities: [
        for (final e in r['maskedEntities'] as List)
          MaskedEntity.parse(e as String),
      ],
      reply: r['reply'] as String,
      gatewayLatencyMs: (r['gatewayLatencyMs'] as num).toInt(),
      llmMode: r['llmMode'] as String?,
    );
  }
}
