import 'package:flutter/material.dart';

import '../speech/speech_service.dart';

/// Lets the user pick a Tamil, Hindi or English locale the device reports.
Future<SpeechLocale?> showLocaleSheet(
  BuildContext context, {
  required List<SpeechLocale> locales,
  SpeechLocale? selected,
}) {
  return showModalBottomSheet<SpeechLocale>(
    context: context,
    showDragHandle: true,
    builder: (context) => SafeArea(
      child: ListView(
        shrinkWrap: true,
        children: [
          const ListTile(title: Text('Speak in…')),
          for (final locale in locales)
            ListTile(
              key: Key('locale-${locale.id}'),
              leading: Icon(
                locale == selected
                    ? Icons.radio_button_checked
                    : Icons.radio_button_off,
              ),
              title: Text(
                '${locale.language.label} (${locale.language.nativeLabel})',
              ),
              subtitle: Text(locale.name),
              onTap: () => Navigator.of(context).pop(locale),
            ),
        ],
      ),
    ),
  );
}
