import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/theme/app_theme.dart';
import '../../domain/entities/chat_enums.dart';
import '../controller/chat_state.dart';
import '../controller/speech_controller.dart';
import '../failure_text.dart';
import '../providers/chat_providers.dart';
import '../providers/speech_providers.dart';
import '../widgets/customer_switcher.dart';
import '../widgets/issue_banner.dart';
import '../widgets/locale_sheet.dart';
import '../widgets/message_bubble.dart';

class ChatPage extends ConsumerStatefulWidget {
  const ChatPage({super.key});

  @override
  ConsumerState<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends ConsumerState<ChatPage> {
  final _text = TextEditingController();

  /// Text that was in the box when listening started; the transcript is
  /// appended to it instead of replacing what the user typed.
  String _prefix = '';

  /// Last transcript put into the box. The message is sent as `voice` only
  /// while that transcript is still in the text.
  String _lastTranscript = '';

  InputMode get _mode =>
      _lastTranscript.isNotEmpty && _text.text.contains(_lastTranscript)
      ? InputMode.voice
      : InputMode.text;

  void _resetVoice() {
    _prefix = '';
    _lastTranscript = '';
  }

  @override
  void dispose() {
    // Providers are autoDispose: leaving this page cancels in-flight requests
    // and stops speech recognition.
    _text.dispose();
    super.dispose();
  }

  void _send() {
    final sent = ref
        .read(chatControllerProvider.notifier)
        .send(_text.text, inputMode: _mode);
    if (sent) {
      _text.clear();
      _resetVoice();
    }
  }

  Future<void> _micPressed({bool changeLanguage = false}) async {
    final speech = ref.read(speechControllerProvider.notifier);
    final current = ref.read(speechControllerProvider);
    if (current.isListening) {
      await speech.stopListening();
      return;
    }
    if (current.phase == SpeechPhase.preparing) return;
    if (!await speech.prepare() || !mounted) return;

    final state = ref.read(speechControllerProvider);
    var locale = state.selected;
    if (locale == null || changeLanguage) {
      locale = await showLocaleSheet(
        context,
        locales: state.locales,
        selected: state.selected,
      );
    }
    if (locale == null || !mounted) return;
    _prefix = _text.text.trimRight();
    await speech.startListening(locale);
  }

  @override
  Widget build(BuildContext context) {
    final chat = ref.watch(chatControllerProvider);
    final speech = ref.watch(speechControllerProvider);
    final fake = ref.watch(usingFakeRepositoryProvider);
    final voiceEnabled = ref.watch(voiceEnabledProvider);

    // Put the transcript in the box for editing; never send automatically.
    ref.listen(speechControllerProvider.select((s) => s.transcriptSeq), (_, _) {
      final transcript = ref.read(speechControllerProvider).transcript.trim();
      if (transcript.isEmpty) return;
      final text = _prefix.isEmpty ? transcript : '$_prefix $transcript';
      _lastTranscript = transcript;
      _text.value = TextEditingValue(
        text: text,
        selection: TextSelection.collapsed(offset: text.length),
      );
    });

    return Scaffold(
      appBar: AppBar(
        title: const Text('Kaval AI'),
        actions: [
          CustomerSwitcher(
            selected: chat.customer,
            onChanged: (c) {
              ref.read(chatControllerProvider.notifier).switchCustomer(c);
              _text.clear();
              _resetVoice();
            },
          ),
        ],
        bottom: fake
            ? PreferredSize(
                preferredSize: const Size.fromHeight(AppSizes.space3),
                child: Padding(
                  padding: const EdgeInsets.only(bottom: AppSizes.space1 / 2),
                  child: Text(
                    'Demo mode: offline fake gateway',
                    key: const Key('fake-banner'),
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: Theme.of(context).appBarTheme.foregroundColor,
                    ),
                  ),
                ),
              )
            : null,
      ),
      body: Column(
        children: [
          Expanded(child: _MessageList(messages: chat.messages)),
          if (speech.issue != null)
            IssueBanner(
              text: speechIssueText(speech.issue!),
              onDismiss: ref
                  .read(speechControllerProvider.notifier)
                  .dismissIssue,
            ),
          _InputBar(
            controller: _text,
            sending: chat.isSending,
            listening: speech.isListening,
            preparing: speech.phase == SpeechPhase.preparing,
            language: speech.selected?.language.nativeLabel,
            onSend: _send,
            voiceEnabled: voiceEnabled,
            onMic: _micPressed,
            onChangeLanguage: () => _micPressed(changeLanguage: true),
          ),
        ],
      ),
    );
  }
}

class _MessageList extends ConsumerWidget {
  const _MessageList({required this.messages});

  final List<ChatMessage> messages;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (messages.isEmpty) {
      final voice = ref.watch(voiceEnabledProvider);
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSizes.space3),
          child: Text(
            'Ask the demo bank assistant something.\n'
            '${voice ? 'Type, or tap the mic to speak' : 'Type'} '
            'in Tamil, Hindi or English.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    final reversed = messages.reversed.toList(growable: false);
    return ListView.builder(
      reverse: true,
      itemCount: reversed.length,
      itemBuilder: (context, i) {
        final m = reversed[i];
        return MessageBubble(
          key: ValueKey(m.id),
          message: m,
          onRetry: () => ref.read(chatControllerProvider.notifier).retry(m.id),
        );
      },
    );
  }
}

/// Limits input to [ChatState.maxMessageLength] Unicode code points, the
/// same unit the gateway validates, so the box never accepts a message that
/// the controller or the server would reject.
class CodePointLimitFormatter extends TextInputFormatter {
  const CodePointLimitFormatter();

  @override
  TextEditingValue formatEditUpdate(
    TextEditingValue oldValue,
    TextEditingValue newValue,
  ) {
    if (ChatState.lengthOf(newValue.text) <= ChatState.maxMessageLength) {
      return newValue;
    }
    final truncated = String.fromCharCodes(
      newValue.text.runes.take(ChatState.maxMessageLength),
    );
    return TextEditingValue(
      text: truncated,
      selection: TextSelection.collapsed(offset: truncated.length),
    );
  }
}

class _InputBar extends StatelessWidget {
  const _InputBar({
    required this.controller,
    required this.sending,
    required this.listening,
    required this.preparing,
    required this.language,
    required this.voiceEnabled,
    required this.onSend,
    required this.onMic,
    required this.onChangeLanguage,
  });

  final TextEditingController controller;
  final bool sending;
  final bool listening;
  final bool preparing;
  final String? language;
  final bool voiceEnabled;
  final VoidCallback onSend;
  final VoidCallback onMic;
  final VoidCallback onChangeLanguage;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Material(
      // Input bar sits on Background, above the Surface chat area.
      color: theme.colorScheme.surface,
      child: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(AppSizes.space1),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              if (language != null)
                Padding(
                  padding: const EdgeInsets.only(right: AppSizes.space1),
                  child: ActionChip(
                    key: const Key('language-chip'),
                    label: Text(language!),
                    onPressed: listening ? null : onChangeLanguage,
                  ),
                ),
              IconButton.filledTonal(
                key: const Key('mic-button'),
                tooltip: !voiceEnabled
                    ? 'Voice coming soon'
                    : listening
                    ? 'Stop listening'
                    : 'Push to talk',
                // Greyed out while voice is turned off; long-press shows why.
                onPressed: !voiceEnabled || preparing ? null : onMic,
                icon: Icon(listening ? Icons.stop : Icons.mic),
              ),
              const SizedBox(width: AppSizes.space1),
              Expanded(
                child: TextField(
                  key: const Key('message-field'),
                  controller: controller,
                  minLines: 1,
                  maxLines: 4,
                  textInputAction: TextInputAction.newline,
                  inputFormatters: const [CodePointLimitFormatter()],
                  // Border, fill and padding come from the theme.
                  decoration: InputDecoration(
                    hintText: listening ? 'Listening…' : 'Message',
                  ),
                ),
              ),
              const SizedBox(width: AppSizes.space1),
              ValueListenableBuilder<TextEditingValue>(
                valueListenable: controller,
                builder: (_, value, _) => IconButton.filled(
                  key: const Key('send-button'),
                  tooltip: 'Send',
                  onPressed: sending || value.text.trim().isEmpty
                      ? null
                      : onSend,
                  icon: const Icon(Icons.send),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
