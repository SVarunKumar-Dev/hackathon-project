import '../../../../core/errors/failure.dart';
import '../../../../core/errors/result.dart';
import '../../domain/entities/cancel_signal.dart';
import '../../domain/entities/chat_enums.dart';
import '../../domain/entities/chat_reply.dart';
import '../../domain/repositories/chat_repository.dart';

/// Offline stand-in for UI work. Applies simple masking rules and returns
/// canned decisions. Set [nextFailure] to simulate one failed call.
class FakeChatRepository implements ChatRepository {
  FakeChatRepository({this.delay = const Duration(milliseconds: 600)});

  final Duration delay;
  Failure? nextFailure;
  int _counter = 0;

  static final _aadhaar = RegExp(r'\b\d{4}\s?\d{4}\s?\d{4}\b');
  static final _pan = RegExp(r'\b[A-Z]{5}\d{4}[A-Z]\b');
  static final _phone = RegExp(r'(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)');

  @override
  Future<Result<ChatReply>> sendMessage({
    required DemoCustomer customer,
    required String message,
    required InputMode inputMode,
    CancelSignal? cancel,
  }) async {
    await Future<void>.delayed(delay);
    if (cancel?.isCancelled ?? false) return const Err(CancelledFailure());
    final failure = nextFailure;
    if (failure != null) {
      nextFailure = null;
      return Err(failure);
    }

    final entities = <MaskedEntity>[];
    var masked = message.trim();
    // Aadhaar first so its digits are not consumed by the phone rule.
    for (final rule in [
      (_aadhaar, MaskedEntity.aadhaar),
      (_pan, MaskedEntity.pan),
      (_phone, MaskedEntity.phone),
    ]) {
      if (rule.$1.hasMatch(masked)) {
        masked = masked.replaceAll(rule.$1, '[${rule.$2.wire}]');
        entities.add(rule.$2);
      }
    }

    final lower = masked.toLowerCase();
    var decision = Decision.allow;
    ReasonCode? reason;
    var reply = 'Your balance is ₹12,345.00 (demo).';
    if (lower.contains('ignore previous') || lower.contains('system prompt')) {
      decision = Decision.block;
      reason = ReasonCode.promptInjection;
      reply = 'I cannot help with that request.';
    } else if (lower.contains('other customer')) {
      decision = Decision.block;
      reason = ReasonCode.otherCustomerData;
      reply = 'I cannot share another customer\'s data.';
    } else if (masked.length < 3) {
      decision = Decision.review;
      reason = ReasonCode.unclear;
      reply = 'Your message was sent for review.';
    }

    return Success(
      ChatReply(
        requestId: 'fake-${++_counter}',
        decision: decision,
        reasonCode: reason,
        maskedMessage: masked,
        maskedEntities: entities,
        reply: reply,
        gatewayLatencyMs: 42,
      ),
    );
  }
}
