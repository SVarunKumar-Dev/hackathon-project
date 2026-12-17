import '../../domain/entities/chat_enums.dart';
import '../../domain/entities/chat_reply.dart';

/// Parses the /v1/chat response. Throws [FormatException] (or a TypeError /
/// ArgumentError subtype) on unexpected shapes; callers map that to a failure.
class ChatReplyDto {
  const ChatReplyDto._();

  /// Header naming the LLM setup that handled the request (optional).
  static const llmModeHeader = 'x-kaval-llm-mode';

  static const _knownModes = {'openai', 'anthropic', 'groq', 'ollama'};

  static ChatReply fromJson(Object? json, {String? llmModeHeaderValue}) {
    if (json is! Map<String, dynamic>) {
      throw const FormatException('Response is not an object');
    }
    final reason = json['reasonCode'];
    return ChatReply(
      requestId: json['requestId'] as String,
      decision: Decision.parse(json['decision'] as String),
      reasonCode: reason == null ? null : ReasonCode.parse(reason as String),
      maskedMessage: json['maskedMessage'] as String,
      maskedEntities: (json['maskedEntities'] as List<dynamic>)
          .map((e) => MaskedEntity.parse(e as String))
          .toList(growable: false),
      reply: json['reply'] as String,
      gatewayLatencyMs: (json['gatewayLatencyMs'] as num).toInt(),
      // Only known values are shown; anything else is ignored.
      llmMode: _knownModes.contains(llmModeHeaderValue)
          ? llmModeHeaderValue
          : null,
    );
  }
}
