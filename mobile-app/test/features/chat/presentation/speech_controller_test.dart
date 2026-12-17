import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/features/chat/presentation/controller/speech_controller.dart';
import 'package:kaval_ai/features/chat/presentation/providers/speech_providers.dart';
import 'package:kaval_ai/features/chat/presentation/speech/speech_service.dart';

import '../../../helpers/fakes.dart';

void main() {
  late FakeSpeechService service;
  late ProviderContainer container;

  SpeechState read() => container.read(speechControllerProvider);
  SpeechController notifier() =>
      container.read(speechControllerProvider.notifier);

  setUp(() {
    service = FakeSpeechService();
    container = ProviderContainer(
      overrides: [speechServiceProvider.overrideWithValue(service)],
    );
    container.listen(speechControllerProvider, (_, _) {});
  });
  tearDown(() => container.dispose());

  test('prepare loads locales', () async {
    expect(await notifier().prepare(), isTrue);
    expect(read().locales.map((l) => l.language), [
      SpeechLanguage.tamil,
      SpeechLanguage.hindi,
      SpeechLanguage.english,
    ]);
    expect(read().issue, isNull);
  });

  test('permission denied is reported', () async {
    service.init = SpeechInit.permissionDenied;
    expect(await notifier().prepare(), isFalse);
    expect(read().issue, SpeechIssue.permissionDenied);
  });

  test('recogniser unavailable is reported', () async {
    service.init = SpeechInit.unavailable;
    expect(await notifier().prepare(), isFalse);
    expect(read().issue, SpeechIssue.unavailable);
  });

  test('no Tamil/Hindi/English locale is reported as unavailable', () async {
    service.available = [];
    expect(await notifier().prepare(), isFalse);
    expect(read().issue, SpeechIssue.unavailable);
  });

  test('transcript is exposed, listening ends on final result', () async {
    await notifier().prepare();
    await notifier().startListening(read().locales.first);
    expect(read().isListening, isTrue);
    expect(service.listenedLocale, 'ta_IN');

    service.say('en balance', isFinal: false);
    expect(read().transcript, 'en balance');
    expect(read().isListening, isTrue);

    service.say('en balance evvalavu', isFinal: true);
    expect(read().transcript, 'en balance evvalavu');
    expect(read().transcriptSeq, 2);
    expect(read().isListening, isFalse);
  });

  test('stopListening stops the service', () async {
    await notifier().prepare();
    await notifier().startListening(read().locales.last);
    await notifier().stopListening();
    expect(service.stopCalls, 1);
    expect(read().isListening, isFalse);
  });

  test('platform error during listening surfaces an issue', () async {
    await notifier().prepare();
    await notifier().startListening(read().locales.first);
    service.onIssue!(SpeechIssue.permissionDenied);
    expect(read().issue, SpeechIssue.permissionDenied);
    expect(read().isListening, isFalse);
  });

  test('listen failure surfaces an issue; dismiss clears it', () async {
    await notifier().prepare();
    service.listenThrows = true;
    await notifier().startListening(read().locales.first);
    expect(read().issue, SpeechIssue.failed);
    notifier().dismissIssue();
    expect(read().issue, isNull);
  });

  test('dispose cancels speech recognition', () async {
    await notifier().prepare();
    container.dispose();
    expect(service.cancelCalls, 1);
  });

  test('locale ids map to languages', () {
    expect(SpeechLanguage.fromLocaleId('ta-IN'), SpeechLanguage.tamil);
    expect(SpeechLanguage.fromLocaleId('hi_IN'), SpeechLanguage.hindi);
    expect(SpeechLanguage.fromLocaleId('en_US'), SpeechLanguage.english);
    expect(SpeechLanguage.fromLocaleId('fr_FR'), isNull);
  });
}
