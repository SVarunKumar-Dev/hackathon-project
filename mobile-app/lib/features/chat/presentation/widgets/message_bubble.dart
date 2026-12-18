import 'package:flutter/material.dart';

import '../../../../core/theme/app_theme.dart';
import '../controller/chat_state.dart';
import '../failure_text.dart';
import 'decision_badge.dart';
import 'received_panel.dart';

class MessageBubble extends StatelessWidget {
  const MessageBubble({super.key, required this.message, this.onRetry});

  final ChatMessage message;

  /// Called when the user taps Retry on a failed bubble.
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final colors = KavalColors.of(context);
    final isUser = message.role == MessageRole.user;
    final failed = message.status == MessageStatus.failed;
    // Failed bubbles are white with an Error border, so Error text stays readable.
    final bg = failed
        ? colors.botBubble
        : isUser
        ? colors.userBubble
        : colors.botBubble;
    final reply = message.reply;
    // User bubbles carry their own list; assistant bubbles read it from reply.
    final masked = reply?.maskedEntities ?? message.maskedEntities;

    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: MediaQuery.sizeOf(context).width * 0.82,
        ),
        child: Padding(
          padding: const EdgeInsets.symmetric(
            vertical: AppSizes.space1 / 2,
            horizontal: AppSizes.space2,
          ),
          // Material (not a colored box) so the ExpansionTile's ink shows.
          child: Material(
            color: bg,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(AppSizes.radius),
              side: failed
                  ? BorderSide(color: scheme.error, width: 2)
                  : BorderSide.none,
            ),
            clipBehavior: Clip.antiAlias,
            child: Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: AppSizes.space2,
                vertical: AppSizes.space1,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  // Wraps long messages; no maxLines so Tamil/Hindi never truncate.
                  _MaskedText(
                    message.text,
                    highlight: masked.isNotEmpty,
                    background: colors.masked,
                    foreground: colors.onMasked,
                  ),
                  if (message.decision != null) ...[
                    const SizedBox(height: AppSizes.space1),
                    Wrap(
                      spacing: AppSizes.space1,
                      runSpacing: AppSizes.space1,
                      children: [
                        DecisionBadge(decision: message.decision!),
                        if (masked.isNotEmpty) MaskedBadge(entities: masked),
                      ],
                    ),
                  ],
                  if (message.status == MessageStatus.sending) ...[
                    const SizedBox(height: AppSizes.space1),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const SizedBox(
                          width: AppSizes.space2,
                          height: AppSizes.space2,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        ),
                        const SizedBox(width: AppSizes.space1),
                        Text('Sending…', style: theme.textTheme.bodySmall),
                      ],
                    ),
                  ],
                  if (failed && message.failure != null) ...[
                    const SizedBox(height: AppSizes.space1),
                    Text(
                      failureText(message.failure!),
                      key: const Key('failure-text'),
                      style: theme.textTheme.bodyMedium?.copyWith(
                        color: scheme.error,
                      ),
                    ),
                    if (message.failure!.isRetryable)
                      TextButton.icon(
                        onPressed: onRetry,
                        icon: const Icon(Icons.refresh),
                        label: const Text('Retry'),
                      ),
                  ],
                  if (reply != null) ReceivedPanel(reply: reply),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Message text with gateway placeholders ([AADHAAR], [PAN], [PHONE]) shown
/// as highlighted chips, so it is obvious what was hidden from the AI.
/// Wraps long messages; no maxLines so Tamil/Hindi never truncate.
class _MaskedText extends StatelessWidget {
  const _MaskedText(
    this.text, {
    required this.highlight,
    required this.background,
    required this.foreground,
  });

  final String text;
  final bool highlight;
  final Color background;
  final Color foreground;

  static final _placeholder = RegExp(r'\[(AADHAAR|PAN|PHONE)\]');

  @override
  Widget build(BuildContext context) {
    if (!highlight || !_placeholder.hasMatch(text)) {
      return Text(text, softWrap: true);
    }
    final style = TextStyle(
      backgroundColor: background,
      color: foreground,
      fontWeight: FontWeight.w700,
    );
    final spans = <TextSpan>[];
    var start = 0;
    for (final m in _placeholder.allMatches(text)) {
      if (m.start > start) {
        spans.add(TextSpan(text: text.substring(start, m.start)));
      }
      spans.add(TextSpan(text: m.group(0), style: style));
      start = m.end;
    }
    if (start < text.length) spans.add(TextSpan(text: text.substring(start)));
    return Text.rich(
      TextSpan(children: spans),
      key: const Key('masked-text'),
      softWrap: true,
    );
  }
}
