import 'package:flutter/material.dart';

import '../../../../core/theme/app_theme.dart';

class IssueBanner extends StatelessWidget {
  const IssueBanner({super.key, required this.text, required this.onDismiss});

  final String text;
  final VoidCallback onDismiss;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Material(
      color: scheme.errorContainer,
      child: Padding(
        padding: const EdgeInsets.only(left: AppSizes.space2),
        child: Row(
          children: [
            Icon(Icons.mic_off, color: scheme.onErrorContainer),
            const SizedBox(width: AppSizes.space2),
            Expanded(
              child: Text(
                text,
                key: const Key('issue-text'),
                style: TextStyle(color: scheme.onErrorContainer),
              ),
            ),
            IconButton(
              tooltip: 'Dismiss',
              onPressed: onDismiss,
              icon: Icon(Icons.close, color: scheme.onErrorContainer),
            ),
          ],
        ),
      ),
    );
  }
}
