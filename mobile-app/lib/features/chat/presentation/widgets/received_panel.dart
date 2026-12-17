import 'package:flutter/material.dart';

import '../../../../core/theme/app_theme.dart';
import '../../domain/entities/chat_reply.dart';

/// Expandable "What the AI received" details for one reply.
class ReceivedPanel extends StatelessWidget {
  const ReceivedPanel({super.key, required this.reply});

  final ChatReply reply;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final entities = reply.maskedEntities.isEmpty
        ? 'None'
        : reply.maskedEntities.map((e) => e.wire).join(', ');
    return ExpansionTile(
      key: const Key('received-panel'),
      // No divider lines above/below the panel.
      shape: const Border(),
      collapsedShape: const Border(),
      tilePadding: EdgeInsets.zero,
      minTileHeight: AppSizes.touchTarget,
      title: Text(
        'What the AI received',
        style: theme.textTheme.bodySmall?.copyWith(fontWeight: FontWeight.w600),
      ),
      childrenPadding: const EdgeInsets.only(bottom: AppSizes.space1),
      expandedCrossAxisAlignment: CrossAxisAlignment.start,
      expandedAlignment: Alignment.centerLeft,
      children: [
        _Row('maskedMessage', reply.maskedMessage),
        _Row('maskedEntities', entities),
        _Row('reasonCode', reply.reasonCode?.wire ?? 'None'),
        _Row('latency', '${reply.gatewayLatencyMs} ms'),
        if (reply.llmMode != null) _Row('answeredBy', reply.llmMode!),
      ],
    );
  }
}

class _Row extends StatelessWidget {
  const _Row(this.label, this.value);

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: AppSizes.space1 / 4),
      child: Text.rich(
        TextSpan(
          children: [
            TextSpan(
              text: '$label: ',
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
            TextSpan(text: value),
          ],
        ),
        style: Theme.of(context).textTheme.bodySmall,
      ),
    );
  }
}
