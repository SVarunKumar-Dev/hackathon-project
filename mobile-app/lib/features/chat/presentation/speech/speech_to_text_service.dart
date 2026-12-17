import 'package:speech_to_text/speech_to_text.dart';

import 'speech_service.dart';

class SpeechToTextService implements SpeechService {
  SpeechToTextService([SpeechToText? speech])
    : _speech = speech ?? SpeechToText();

  final SpeechToText _speech;

  @override
  Future<SpeechInit> initialize({
    required void Function(SpeechIssue issue) onIssue,
    required void Function() onDone,
  }) async {
    try {
      final ok = await _speech.initialize(
        onError: (e) => onIssue(_mapError(e.errorMsg)),
        onStatus: (s) {
          if (s == 'done' || s == 'notListening') onDone();
        },
      );
      if (ok) return SpeechInit.ready;
      return await _speech.hasPermission
          ? SpeechInit.unavailable
          : SpeechInit.permissionDenied;
    } on Object {
      return SpeechInit.unavailable;
    }
  }

  @override
  Future<List<SpeechLocale>> locales() async {
    final all = await _speech.locales();
    final result = <SpeechLocale>[];
    for (final l in all) {
      final language = SpeechLanguage.fromLocaleId(l.localeId);
      if (language != null) {
        result.add(
          SpeechLocale(id: l.localeId, name: l.name, language: language),
        );
      }
    }
    return result;
  }

  @override
  Future<void> listen({
    required String localeId,
    required void Function(String words, bool isFinal) onResult,
  }) async {
    await _speech.listen(
      onResult: (r) => onResult(r.recognizedWords, r.finalResult),
      listenOptions: SpeechListenOptions(
        partialResults: true,
        localeId: localeId,
        listenFor: const Duration(seconds: 30),
        pauseFor: const Duration(seconds: 4),
      ),
    );
  }

  @override
  Future<void> stop() => _speech.stop();

  @override
  Future<void> cancel() => _speech.cancel();

  static SpeechIssue _mapError(String code) {
    switch (code) {
      case 'error_permission':
        return SpeechIssue.permissionDenied;
      case 'error_speech_timeout':
      case 'error_no_match':
        return SpeechIssue.noSpeech;
      case 'error_language_not_supported':
      case 'error_language_unavailable':
      case 'error_network_unavailable':
        return SpeechIssue.unavailable;
      default:
        return SpeechIssue.failed;
    }
  }
}
