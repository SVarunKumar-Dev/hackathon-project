import 'package:flutter/material.dart';

import '../../../../core/theme/app_theme.dart';
import '../../domain/entities/chat_enums.dart';

/// Demo-customer picker. Switching clears the chat (handled by the controller).
class CustomerSwitcher extends StatelessWidget {
  const CustomerSwitcher({
    super.key,
    required this.selected,
    required this.onChanged,
  });

  final DemoCustomer selected;
  final ValueChanged<DemoCustomer> onChanged;

  @override
  Widget build(BuildContext context) {
    return PopupMenuButton<DemoCustomer>(
      key: const Key('customer-switcher'),
      tooltip: 'Switch demo customer',
      initialValue: selected,
      onSelected: onChanged,
      itemBuilder: (_) => [
        for (final c in DemoCustomer.values)
          PopupMenuItem(value: c, child: Text(c.label)),
      ],
      child: Container(
        constraints: const BoxConstraints(minHeight: AppSizes.touchTarget),
        padding: const EdgeInsets.symmetric(horizontal: AppSizes.space2),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.person),
            const SizedBox(width: AppSizes.space1),
            Text(selected.label),
            const Icon(Icons.arrow_drop_down),
          ],
        ),
      ),
    );
  }
}
