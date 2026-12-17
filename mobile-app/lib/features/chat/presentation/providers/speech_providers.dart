import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../controller/speech_controller.dart';
import '../speech/speech_service.dart';
import '../speech/speech_to_text_service.dart';

final speechServiceProvider = Provider.autoDispose<SpeechService>(
  (ref) => SpeechToTextService(),
);

final speechControllerProvider =
    NotifierProvider.autoDispose<SpeechController, SpeechState>(
      SpeechController.new,
    );
