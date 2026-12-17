import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers/speech_providers.dart';
import '../speech/speech_service.dart';

enum SpeechPhase { idle, preparing, listening }

class SpeechState {
  const SpeechState({
    this.phase = SpeechPhase.idle,
    this.locales = const [],
    this.selected,
    this.issue,
    this.transcript = '',
    this.transcriptSeq = 0,
  });

  final SpeechPhase phase;

  /// Tamil / Hindi / English locales the device reports.
  final List<SpeechLocale> locales;
  final SpeechLocale? selected;
  final SpeechIssue? issue;

  /// Latest transcript. [transcriptSeq] increments on every update so the UI
  /// can react even when the text repeats. Never sent automatically.
  final String transcript;
  final int transcriptSeq;

  bool get isListening => phase == SpeechPhase.listening;

  SpeechState copyWith({
    SpeechPhase? phase,
    List<SpeechLocale>? locales,
    SpeechLocale? selected,
    SpeechIssue? issue,
    bool clearIssue = false,
    String? transcript,
    int? transcriptSeq,
  }) => SpeechState(
    phase: phase ?? this.phase,
    locales: locales ?? this.locales,
    selected: selected ?? this.selected,
    issue: clearIssue ? null : (issue ?? this.issue),
    transcript: transcript ?? this.transcript,
    transcriptSeq: transcriptSeq ?? this.transcriptSeq,
  );
}

class SpeechController extends Notifier<SpeechState> {
  bool _ready = false;

  @override
  SpeechState build() {
    final service = ref.watch(speechServiceProvider);
    ref.onDispose(() => service.cancel());
    return const SpeechState();
  }

  SpeechService get _service => ref.read(speechServiceProvider);

  /// Initialises recognition and loads supported locales. Returns true when at
  /// least one Tamil/Hindi/English locale is available.
  Future<bool> prepare() async {
    if (_ready && state.locales.isNotEmpty) return true;
    state = state.copyWith(phase: SpeechPhase.preparing, clearIssue: true);
    final init = await _service.initialize(onIssue: _onIssue, onDone: _onDone);
    if (!ref.mounted) return false;
    switch (init) {
      case SpeechInit.permissionDenied:
        _fail(SpeechIssue.permissionDenied);
        return false;
      case SpeechInit.unavailable:
        _fail(SpeechIssue.unavailable);
        return false;
      case SpeechInit.ready:
        break;
    }
    List<SpeechLocale> locales;
    try {
      locales = await _service.locales();
    } on Object {
      locales = const [];
    }
    if (!ref.mounted) return false;
    if (locales.isEmpty) {
      _fail(SpeechIssue.unavailable);
      return false;
    }
    _ready = true;
    state = state.copyWith(phase: SpeechPhase.idle, locales: locales);
    return true;
  }

  Future<void> startListening(SpeechLocale locale) async {
    if (state.isListening) return;
    state = state.copyWith(
      phase: SpeechPhase.listening,
      selected: locale,
      clearIssue: true,
    );
    try {
      await _service.listen(
        localeId: locale.id,
        onResult: (words, isFinal) {
          if (!ref.mounted) return;
          state = state.copyWith(
            transcript: words,
            transcriptSeq: state.transcriptSeq + 1,
            phase: isFinal ? SpeechPhase.idle : null,
          );
        },
      );
    } on Object {
      if (ref.mounted) _fail(SpeechIssue.failed);
    }
  }

  Future<void> stopListening() async {
    if (!state.isListening) return;
    state = state.copyWith(phase: SpeechPhase.idle);
    await _service.stop();
  }

  void dismissIssue() => state = state.copyWith(clearIssue: true);

  void _onIssue(SpeechIssue issue) {
    if (ref.mounted) _fail(issue);
  }

  void _onDone() {
    if (ref.mounted && state.isListening) {
      state = state.copyWith(phase: SpeechPhase.idle);
    }
  }

  void _fail(SpeechIssue issue) =>
      state = state.copyWith(phase: SpeechPhase.idle, issue: issue);
}
