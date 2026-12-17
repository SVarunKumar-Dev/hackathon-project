enum SpeechInit { ready, permissionDenied, unavailable }

enum SpeechIssue { permissionDenied, unavailable, noSpeech, failed }

/// Languages offered for push to talk.
enum SpeechLanguage {
  tamil('ta', 'Tamil', 'தமிழ்'),
  hindi('hi', 'Hindi', 'हिन्दी'),
  english('en', 'English', 'English');

  const SpeechLanguage(this.code, this.label, this.nativeLabel);
  final String code;
  final String label;
  final String nativeLabel;

  static SpeechLanguage? fromLocaleId(String id) {
    final code = id.split(RegExp('[_-]')).first.toLowerCase();
    for (final l in values) {
      if (l.code == code) return l;
    }
    return null;
  }
}

class SpeechLocale {
  const SpeechLocale({
    required this.id,
    required this.name,
    required this.language,
  });

  final String id;
  final String name;
  final SpeechLanguage language;

  @override
  bool operator ==(Object other) => other is SpeechLocale && other.id == id;

  @override
  int get hashCode => id.hashCode;
}

/// Thin seam over the platform recogniser so it can be faked in tests.
abstract interface class SpeechService {
  Future<SpeechInit> initialize({
    required void Function(SpeechIssue issue) onIssue,
    required void Function() onDone,
  });

  /// Tamil/Hindi/English locales the device reports.
  Future<List<SpeechLocale>> locales();

  Future<void> listen({
    required String localeId,
    required void Function(String words, bool isFinal) onResult,
  });

  Future<void> stop();

  Future<void> cancel();
}
