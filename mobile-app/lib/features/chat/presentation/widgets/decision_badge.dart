import 'package:flutter/material.dart';

import '../../../../core/theme/app_theme.dart';
import '../../domain/entities/chat_enums.dart';

/// Status label: always the word plus an icon, never colour alone.
class DecisionBadge extends StatelessWidget {
  const DecisionBadge({super.key, required this.decision});

  final Decision decision;

  @override
  Widget build(BuildContext context) {
    final colors = KavalColors.of(context);
    final (label, icon, bg, fg) = switch (decision) {
      Decision.allow => (
        'Allowed',
        Icons.check_circle,
        colors.allowed,
        colors.onAllowed,
      ),
      Decision.block => (
        'Blocked',
        Icons.block,
        colors.blocked,
        colors.onBlocked,
      ),
      Decision.review => (
        'Review',
        Icons.hourglass_top,
        colors.review,
        colors.onReview,
      ),
    };
    return Semantics(
      label: 'Decision: $label',
      excludeSemantics: true,
      child: StatusLabel(
        key: Key('badge-${decision.name}'),
        label: label,
        icon: icon,
        background: bg,
        foreground: fg,
        outlined: decision == Decision.review,
      ),
    );
  }
}

/// "Masked" label shown when personal numbers were replaced before the AI saw the message.
class MaskedBadge extends StatelessWidget {
  const MaskedBadge({super.key, required this.entities});

  final List<MaskedEntity> entities;

  @override
  Widget build(BuildContext context) {
    final colors = KavalColors.of(context);
    final label = 'Masked: ${entities.map((e) => e.wire).join(', ')}';
    return Semantics(
      label: label,
      excludeSemantics: true,
      child: StatusLabel(
        key: const Key('badge-masked'),
        label: label,
        icon: Icons.shield_outlined,
        background: colors.masked,
        foreground: colors.onMasked, // Dark on Secondary, never white
      ),
    );
  }
}

class StatusLabel extends StatelessWidget {
  const StatusLabel({
    super.key,
    required this.label,
    required this.icon,
    required this.background,
    required this.foreground,
    this.outlined = false,
  });

  final String label;
  final IconData icon;
  final Color background;
  final Color foreground;
  final bool outlined;

  @override
  Widget build(BuildContext context) {
    final style = Theme.of(context).textTheme.bodySmall
        ?.copyWith(color: foreground, fontWeight: FontWeight.w600);
    return Container(
      constraints: const BoxConstraints(minHeight: AppSizes.space3),
      padding: const EdgeInsets.symmetric(horizontal: AppSizes.space1),
      decoration: BoxDecoration(
        color: background,
        border: outlined ? Border.all(color: foreground) : null,
        borderRadius: BorderRadius.circular(AppSizes.radius),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: AppSizes.space2, color: foreground),
          const SizedBox(width: AppSizes.space1 / 2),
          Flexible(child: Text(label, style: style)),
        ],
      ),
    );
  }
}
