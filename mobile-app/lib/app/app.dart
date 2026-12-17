import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/config/app_config.dart';
import '../core/theme/app_theme.dart';
import '../features/chat/presentation/pages/chat_page.dart';
import '../features/chat/presentation/providers/chat_providers.dart';

class KavalApp extends ConsumerWidget {
  const KavalApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final mode = ref.watch(backendModeProvider);
    return MaterialApp(
      title: 'Kaval AI',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      themeMode: ThemeMode.light,
      home: mode == BackendMode.misconfigured
          ? const ConfigMissingPage()
          : const ChatPage(),
    );
  }
}

/// Shown instead of silently using fake replies when the build has no gateway
/// config. Names the missing keys only; never shows values.
class ConfigMissingPage extends StatelessWidget {
  const ConfigMissingPage({super.key});

  @override
  Widget build(BuildContext context) {
    final missing = [
      if (AppConfig.baseUrl.isEmpty) 'BASE_URL',
      if (AppConfig.customerToken1.isEmpty) 'CUSTOMER_TOKEN_1',
      if (AppConfig.customerToken2.isEmpty) 'CUSTOMER_TOKEN_2',
    ];
    return Scaffold(
      appBar: AppBar(title: const Text('Kaval AI')),
      body: Padding(
        padding: const EdgeInsets.all(AppSizes.space3),
        child: Column(
          key: const Key('config-missing'),
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Gateway configuration missing',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: AppSizes.space2),
            Text('Missing: ${missing.join(', ')}'),
            const SizedBox(height: AppSizes.space2),
            const SelectableText(
              'Rebuild with:\n'
              'flutter run --dart-define-from-file=env/dev.json\n\n'
              'For offline UI work only:\n'
              'flutter run --dart-define=USE_FAKE_REPO=true',
            ),
          ],
        ),
      ),
    );
  }
}
