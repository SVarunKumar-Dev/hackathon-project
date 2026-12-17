import 'chat_enums.dart';

class ChatReply {
  const ChatReply({
    required this.requestId,
    required this.decision,
    required this.reasonCode,
    required this.maskedMessage,
    required this.maskedEntities,
    required this.reply,
    required this.gatewayLatencyMs,
    this.llmMode,
  });

  final String requestId;
  final Decision decision;
  final ReasonCode? reasonCode;
  final String maskedMessage;
  final List<MaskedEntity> maskedEntities;
  final String reply;
  final int gatewayLatencyMs;

  /// Which LLM setup answered (openai, anthropic, ollama), from the
  /// X-Kaval-LLM-Mode header. Null when an older gateway does not send it.
  final String? llmMode;
}
