import 'package:flutter/material.dart';

/// Kaval AI theme: the ONLY place for colours, fonts and shape tokens.
/// Screens read colours from `Theme.of(context)` or [KavalColors]; never hard-code them.
/// Light theme only.
abstract final class AppColors {
  static const primary = Color(0xFF0B7A6F);
  static const secondary = Color(0xFFF2A31B);
  static const dark = Color(0xFF073B3A);
  static const surface = Color(0xFFEAF4F1);
  static const background = Color(0xFFFFFFFF);
  static const text = Color(0xFF0B2A2B);
  static const mutedText = Color(0xFF526665);
  static const error = Color(0xFFC93C29);
  static const userBubble = Color(0xFF9AD6C8);
  static const border = Color(0xFFC5DCD6);
  static const onPrimary = Color(0xFFFFFFFF);
}

/// Shape and spacing tokens. Spacing is in multiples of 8.
abstract final class AppSizes {
  static const radius = 12.0;
  static const space1 = 8.0;
  static const space2 = 16.0;
  static const space3 = 24.0;
  static const touchTarget = 48.0;
}

/// Bundled fonts (assets/fonts, SIL Open Font License). Tamil and Devanagari are fallbacks
/// so mixed-script messages render offline on any device.
abstract final class AppFonts {
  static const family = 'NotoSans';
  static const fallback = ['NotoSansTamil', 'NotoSansDevanagari'];
}

/// Chat-specific colours that ColorScheme has no slot for.
@immutable
class KavalColors extends ThemeExtension<KavalColors> {
  const KavalColors({
    required this.userBubble,
    required this.botBubble,
    required this.chatBackground,
    required this.allowed,
    required this.onAllowed,
    required this.blocked,
    required this.onBlocked,
    required this.review,
    required this.onReview,
    required this.masked,
    required this.onMasked,
    required this.mutedText,
  });

  final Color userBubble;
  final Color botBubble;
  final Color chatBackground;
  final Color allowed;
  final Color onAllowed;
  final Color blocked;
  final Color onBlocked;
  final Color review;
  final Color onReview;
  final Color masked;
  final Color onMasked; // always Dark: never white text on Secondary
  final Color mutedText;

  static const light = KavalColors(
    userBubble: AppColors.userBubble,
    botBubble: AppColors.background,
    chatBackground: AppColors.surface,
    allowed: AppColors.primary,
    onAllowed: AppColors.onPrimary,
    blocked: AppColors.error,
    onBlocked: AppColors.onPrimary,
    review: AppColors.surface,
    onReview: AppColors.dark,
    masked: AppColors.secondary,
    onMasked: AppColors.dark,
    mutedText: AppColors.mutedText,
  );

  static KavalColors of(BuildContext context) =>
      Theme.of(context).extension<KavalColors>() ?? light;

  @override
  KavalColors copyWith() => this;

  @override
  KavalColors lerp(ThemeExtension<KavalColors>? other, double t) => this;
}

abstract final class AppTheme {
  static const _title = TextStyle(fontSize: 22, fontWeight: FontWeight.w700);
  static const _heading = TextStyle(fontSize: 18, fontWeight: FontWeight.w600);
  static const _body = TextStyle(fontSize: 16, fontWeight: FontWeight.w400);
  static const _caption = TextStyle(fontSize: 13, fontWeight: FontWeight.w400);
  static const _button = TextStyle(fontSize: 16, fontWeight: FontWeight.w600);

  static final _shape = RoundedRectangleBorder(
    borderRadius: BorderRadius.circular(AppSizes.radius),
  );
  static const _minTouch = Size(AppSizes.touchTarget, AppSizes.touchTarget);

  static ThemeData get light {
    const scheme = ColorScheme(
      brightness: Brightness.light,
      primary: AppColors.primary,
      onPrimary: AppColors.onPrimary,
      primaryContainer: AppColors.userBubble,
      onPrimaryContainer: AppColors.text,
      secondary: AppColors.secondary,
      onSecondary: AppColors.dark,
      // Mic button (IconButton.filledTonal): Secondary with a Dark icon.
      secondaryContainer: AppColors.secondary,
      onSecondaryContainer: AppColors.dark,
      tertiary: AppColors.dark,
      onTertiary: AppColors.onPrimary,
      error: AppColors.error,
      onError: AppColors.onPrimary,
      errorContainer: AppColors.error,
      onErrorContainer: AppColors.onPrimary,
      surface: AppColors.background,
      onSurface: AppColors.text,
      onSurfaceVariant: AppColors.mutedText,
      surfaceContainerLowest: AppColors.background,
      surfaceContainerLow: AppColors.background,
      surfaceContainer: AppColors.surface,
      surfaceContainerHigh: AppColors.surface,
      surfaceContainerHighest: AppColors.surface,
      outline: AppColors.mutedText,
      outlineVariant: AppColors.border,
      inverseSurface: AppColors.dark,
      onInverseSurface: AppColors.onPrimary,
      inversePrimary: AppColors.userBubble,
    );

    final textTheme =
        const TextTheme(
          headlineSmall: _title,
          titleLarge: _title,
          titleMedium: _heading,
          titleSmall: _heading,
          bodyLarge: _body,
          bodyMedium: _body,
          bodySmall: _caption,
          labelLarge: _button,
          labelMedium: _caption,
          labelSmall: _caption,
        ).apply(
          fontFamily: AppFonts.family,
          fontFamilyFallback: AppFonts.fallback,
          bodyColor: AppColors.text,
          displayColor: AppColors.text,
        );

    final buttonStyle = ButtonStyle(
      minimumSize: const WidgetStatePropertyAll(_minTouch),
      shape: WidgetStatePropertyAll(_shape),
      textStyle: WidgetStatePropertyAll(textTheme.labelLarge),
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      colorScheme: scheme,
      fontFamily: AppFonts.family,
      fontFamilyFallback: AppFonts.fallback,
      textTheme: textTheme,
      scaffoldBackgroundColor: AppColors.surface,
      materialTapTargetSize: MaterialTapTargetSize.padded,
      extensions: const [KavalColors.light],
      appBarTheme: AppBarTheme(
        backgroundColor: AppColors.dark,
        foregroundColor: AppColors.onPrimary,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        titleTextStyle: textTheme.titleLarge?.copyWith(
          color: AppColors.onPrimary,
        ),
        toolbarTextStyle: textTheme.bodyMedium?.copyWith(
          color: AppColors.onPrimary,
        ),
        iconTheme: const IconThemeData(color: AppColors.onPrimary),
        actionsIconTheme: const IconThemeData(color: AppColors.onPrimary),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: buttonStyle.merge(
          FilledButton.styleFrom(
            backgroundColor: AppColors.primary,
            foregroundColor: AppColors.onPrimary,
          ),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: buttonStyle.merge(
          ElevatedButton.styleFrom(
            backgroundColor: AppColors.primary,
            foregroundColor: AppColors.onPrimary,
          ),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: buttonStyle.merge(
          TextButton.styleFrom(foregroundColor: AppColors.primary),
        ),
      ),
      iconButtonTheme: const IconButtonThemeData(
        style: ButtonStyle(minimumSize: WidgetStatePropertyAll(_minTouch)),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: AppColors.background,
        labelStyle: textTheme.bodySmall,
        side: const BorderSide(color: AppColors.border),
        shape: _shape,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.background,
        hintStyle: textTheme.bodyMedium?.copyWith(color: AppColors.mutedText),
        constraints: const BoxConstraints(minHeight: AppSizes.touchTarget),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: AppSizes.space2,
          vertical: AppSizes.space1,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSizes.radius),
          borderSide: const BorderSide(color: AppColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSizes.radius),
          borderSide: const BorderSide(color: AppColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppSizes.radius),
          borderSide: const BorderSide(color: AppColors.primary, width: 2),
        ),
      ),
      popupMenuTheme: PopupMenuThemeData(
        color: AppColors.background,
        shape: _shape,
        textStyle: textTheme.bodyMedium,
      ),
      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: AppColors.background,
        showDragHandle: true,
      ),
      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: AppColors.primary,
      ),
      dividerTheme: const DividerThemeData(color: AppColors.border),
      listTileTheme: const ListTileThemeData(
        minTileHeight: AppSizes.touchTarget,
        iconColor: AppColors.primary,
      ),
    );
  }
}
