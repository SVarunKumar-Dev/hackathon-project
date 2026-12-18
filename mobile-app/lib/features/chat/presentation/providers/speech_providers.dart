import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/config/app_config.dart';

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

/// Whether the mic button works. Off by default (see AppConfig.voiceEnabled).
final voiceEnabledProvider = Provider<bool>((ref) => AppConfig.voiceEnabled);
