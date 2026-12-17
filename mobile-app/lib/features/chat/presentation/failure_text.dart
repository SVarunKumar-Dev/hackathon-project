import '../../../core/errors/failure.dart';
import 'speech/speech_service.dart';

/// User-facing copy. Never includes message content or tokens.
String failureText(Failure failure) => switch (failure) {
  OfflineFailure() => 'You\'re offline. Check your connection and retry.',
  TimeoutFailure() => 'The request timed out. Please retry.',
  UnauthorizedFailure() =>
    'Not authorised (401). The demo token was rejected; check your env file.',
  ForbiddenFailure() =>
    'Not allowed (403). This token cannot use chat; use a customer token.',
  ValidationFailure(:final serverMessage) =>
    'Message rejected (422). It must be 1 to 1000 characters.'
        '${serverMessage == null ? '' : '\n$serverMessage'}',
  ServiceUnavailableFailure() =>
    'The safety service is unavailable (503). Please retry shortly.',
  CancelledFailure() => 'The request was cancelled.',
  UnknownFailure(:final statusCode) =>
    'Something went wrong${statusCode == null ? '' : ' ($statusCode)'}. Please retry.',
};

String speechIssueText(SpeechIssue issue) => switch (issue) {
  SpeechIssue.permissionDenied =>
    'Microphone permission denied. Allow it in Android settings to use voice.',
  SpeechIssue.unavailable =>
    'Speech recognition is unavailable on this device.',
  SpeechIssue.noSpeech => 'Didn\'t catch that. Tap the mic and try again.',
  SpeechIssue.failed => 'Speech recognition failed. Please try again.',
};
