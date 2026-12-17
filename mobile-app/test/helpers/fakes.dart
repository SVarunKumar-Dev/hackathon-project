import 'dart:async';

import 'package:kaval_ai/core/errors/failure.dart';
import 'package:kaval_ai/core/errors/result.dart';
import 'package:kaval_ai/features/chat/domain/entities/cancel_signal.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_enums.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_reply.dart';
import 'package:kaval_ai/features/chat/domain/repositories/chat_repository.dart';
import 'package:kaval_ai/features/chat/presentation/speech/speech_service.dart';

ChatReply reply({
  String masked = 'hello',
  Decision decision = Decision.allow,
  ReasonCode? reason,
  List<MaskedEntity> entities = const [],
  String text = 'hi there',
}) => ChatReply(
  requestId: 'r',
  decision: decision,
  reasonCode: reason,
  maskedMessage: masked,
  maskedEntities: entities,
  reply: text,
  gatewayLatencyMs: 7,
);

/// Repository whose responses the test completes by hand.
class ScriptedRepository implements ChatRepository {
  final calls = <({DemoCustomer customer, String message, InputMode mode})>[];
  final signals = <CancelSignal?>[];
  final _pending = <Completer<Result<ChatReply>>>[];

  int get pending => _pending.length;

  void complete(Result<ChatReply> result, {int index = 0}) =>
      _pending.removeAt(index).complete(result);

  @override
  Future<Result<ChatReply>> sendMessage({
    required DemoCustomer customer,
    required String message,
    required InputMode inputMode,
    CancelSignal? cancel,
  }) {
    calls.add((customer: customer, message: message, mode: inputMode));
    signals.add(cancel);
    final c = Completer<Result<ChatReply>>();
    _pending.add(c);
    return c.future;
  }
}

class FakeSpeechService implements SpeechService {
  SpeechInit init = SpeechInit.ready;
  List<SpeechLocale> available = [
    const SpeechLocale(
      id: 'ta_IN',
      name: 'Tamil (India)',
      language: SpeechLanguage.tamil,
    ),
    const SpeechLocale(
      id: 'hi_IN',
      name: 'Hindi (India)',
      language: SpeechLanguage.hindi,
    ),
    const SpeechLocale(
      id: 'en_IN',
      name: 'English (India)',
      language: SpeechLanguage.english,
    ),
  ];
  bool listenThrows = false;
  int stopCalls = 0;
  int cancelCalls = 0;
  String? listenedLocale;
  void Function(String, bool)? _onResult;
  void Function(SpeechIssue)? onIssue;
  void Function()? onDone;

  void say(String words, {bool isFinal = false}) =>
      _onResult?.call(words, isFinal);

  @override
  Future<SpeechInit> initialize({
    required void Function(SpeechIssue issue) onIssue,
    required void Function() onDone,
  }) async {
    this.onIssue = onIssue;
    this.onDone = onDone;
    return init;
  }

  @override
  Future<List<SpeechLocale>> locales() async => available;

  @override
  Future<void> listen({
    required String localeId,
    required void Function(String words, bool isFinal) onResult,
  }) async {
    if (listenThrows) throw StateError('boom');
    listenedLocale = localeId;
    _onResult = onResult;
  }

  @override
  Future<void> stop() async => stopCalls++;

  @override
  Future<void> cancel() async => cancelCalls++;
}

const offline = Err<ChatReply>(OfflineFailure());
