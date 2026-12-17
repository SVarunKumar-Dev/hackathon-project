import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/core/theme/app_theme.dart';
import 'package:kaval_ai/features/chat/data/datasources/chat_remote_data_source.dart';
import 'package:kaval_ai/features/chat/data/models/chat_reply_dto.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_enums.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_reply.dart';
import 'package:kaval_ai/features/chat/presentation/controller/chat_state.dart';
import 'package:kaval_ai/features/chat/presentation/widgets/decision_badge.dart';
import 'package:kaval_ai/features/chat/presentation/widgets/message_bubble.dart';

import 'helpers/fake_adapter.dart';

/// Loads the bundled TTFs from disk so text is measured with the real fonts
/// (flutter_test otherwise uses a placeholder font).
Future<void> _loadBundledFonts() async {
  Future<ByteData> read(String file) async =>
      ByteData.sublistView(await File('assets/fonts/$file').readAsBytes());
  for (final (family, prefix) in [
    (AppFonts.family, 'NotoSans'),
    ('NotoSansTamil', 'NotoSansTamil'),
    ('NotoSansDevanagari', 'NotoSansDevanagari'),
  ]) {
    final loader = FontLoader(family);
    for (final weight in ['Regular', 'SemiBold', 'Bold']) {
      loader.addFont(read('$prefix-$weight.ttf'));
    }
    await loader.load();
  }
}

Widget _app(Widget child, {double width = 360}) => MaterialApp(
  theme: AppTheme.light,
  home: MediaQuery(
    data: MediaQueryData(size: Size(width, 800)),
    child: Scaffold(body: SingleChildScrollView(child: child)),
  ),
);

ChatReply _reply({List<MaskedEntity> masked = const []}) => ChatReply(
  requestId: 'r',
  decision: Decision.allow,
  reasonCode: null,
  maskedMessage: 'm',
  maskedEntities: masked,
  reply: 'ok',
  gatewayLatencyMs: 1,
);

double _contrast(Color a, Color b) {
  final la = a.computeLuminance(), lb = b.computeLuminance();
  final hi = la > lb ? la : lb, lo = la > lb ? lb : la;
  return (hi + 0.05) / (lo + 0.05);
}

void main() {
  setUpAll(_loadBundledFonts);

  group('theme tokens', () {
    final theme = AppTheme.light;

    test('palette and light mode', () {
      expect(theme.brightness, Brightness.light);
      expect(theme.colorScheme.primary, const Color(0xFF0B7A6F));
      expect(theme.colorScheme.secondary, const Color(0xFFF2A31B));
      expect(theme.colorScheme.error, const Color(0xFFC93C29));
      expect(theme.scaffoldBackgroundColor, const Color(0xFFEAF4F1));
      expect(theme.appBarTheme.backgroundColor, const Color(0xFF073B3A));
      expect(theme.appBarTheme.foregroundColor, Colors.white);
    });

    test('fonts: Noto Sans with Tamil and Devanagari fallbacks', () {
      final body = theme.textTheme.bodyMedium!;
      expect(body.fontFamily, 'NotoSans');
      expect(body.fontFamilyFallback, ['NotoSansTamil', 'NotoSansDevanagari']);
    });

    test(
      'type scale: title 22 bold, heading 18 semi-bold, body 16, caption 13',
      () {
        final t = theme.textTheme;
        expect(t.titleLarge!.fontSize, 22);
        expect(t.titleLarge!.fontWeight, FontWeight.w700);
        expect(t.titleMedium!.fontSize, 18);
        expect(t.titleMedium!.fontWeight, FontWeight.w600);
        expect(t.bodyMedium!.fontSize, 16);
        expect(t.bodyLarge!.fontSize, 16);
        expect(t.bodySmall!.fontSize, 13);
      },
    );

    test('mic button: Secondary with Dark icon, never white on Secondary', () {
      final s = theme.colorScheme;
      expect(s.secondaryContainer, const Color(0xFFF2A31B));
      expect(s.onSecondaryContainer, const Color(0xFF073B3A));
      expect(s.onSecondary, isNot(Colors.white));
      expect(KavalColors.light.onMasked, const Color(0xFF073B3A));
    });

    test('text/background pairs meet WCAG AA (4.5:1)', () {
      final k = KavalColors.light;
      const text = Color(0xFF0B2A2B);
      for (final (fg, bg, name) in [
        (Colors.white, AppColors.primary, 'white on Primary'),
        (Colors.white, AppColors.dark, 'white on Dark'),
        (Colors.white, AppColors.error, 'white on Error'),
        (AppColors.dark, AppColors.secondary, 'Dark on Secondary'),
        (text, k.userBubble, 'text on user bubble'),
        (text, k.botBubble, 'text on bot bubble'),
        (AppColors.mutedText, AppColors.background, 'muted on white'),
        (AppColors.error, AppColors.background, 'error on white'),
      ]) {
        expect(_contrast(fg, bg), greaterThanOrEqualTo(4.5), reason: name);
      }
    });
  });

  group('status labels show the word', () {
    for (final (d, word) in [
      (Decision.allow, 'Allowed'),
      (Decision.block, 'Blocked'),
      (Decision.review, 'Review'),
    ]) {
      testWidgets(word, (tester) async {
        await tester.pumpWidget(_app(DecisionBadge(decision: d)));
        expect(find.text(word), findsOneWidget);
      });
    }

    testWidgets('Masked label: Secondary background, Dark text', (
      tester,
    ) async {
      await tester.pumpWidget(
        _app(const MaskedBadge(entities: [MaskedEntity.aadhaar])),
      );
      final text = tester.widget<Text>(find.text('Masked: AADHAAR'));
      expect(text.style!.color, AppColors.dark);
      final box = tester.widget<Container>(
        find.descendant(
          of: find.byKey(const Key('badge-masked')),
          matching: find.byType(Container),
        ),
      );
      expect((box.decoration! as BoxDecoration).color, AppColors.secondary);
    });

    testWidgets('bubble shows Masked label only when entities were masked', (
      tester,
    ) async {
      ChatMessage msg(List<MaskedEntity> m) => ChatMessage(
        id: 'a',
        role: MessageRole.assistant,
        text: 'ok',
        decision: Decision.allow,
        reply: _reply(masked: m),
      );
      await tester.pumpWidget(_app(MessageBubble(message: msg(const []))));
      expect(find.byKey(const Key('badge-masked')), findsNothing);
      await tester.pumpWidget(
        _app(MessageBubble(message: msg(const [MaskedEntity.pan]))),
      );
      expect(find.byKey(const Key('badge-masked')), findsOneWidget);
    });
  });

  group('bubble colours', () {
    testWidgets('user bubble #9AD6C8, bot bubble white', (tester) async {
      Color bubbleColor() => tester
          .widget<Material>(
            find
                .descendant(
                  of: find.byType(MessageBubble),
                  matching: find.byType(Material),
                )
                .first,
          )
          .color!;
      await tester.pumpWidget(
        _app(
          const MessageBubble(
            message: ChatMessage(id: 'u', role: MessageRole.user, text: 'hi'),
          ),
        ),
      );
      expect(bubbleColor(), const Color(0xFF9AD6C8));
      await tester.pumpWidget(
        _app(
          const MessageBubble(
            message: ChatMessage(
              id: 'b',
              role: MessageRole.assistant,
              text: 'hi',
            ),
          ),
        ),
      );
      expect(bubbleColor(), Colors.white);
    });
  });

  group('Tamil and Hindi wrap without clipping', () {
    const tamil =
        'என் கணக்கில் உள்ள இருப்பு எவ்வளவு? கடந்த ஐந்து பரிவர்த்தனைகளையும் '
        'காட்டுங்கள், மேலும் என் கடன் நிலையையும் சொல்லுங்கள். நன்றி!';
    const hindi =
        'मेरे खाते में कितना बैलेंस है? पिछले पाँच लेनदेन दिखाइए और मेरे लोन '
        'की स्थिति भी बताइए। धन्यवाद! क्षत्रिय, ज्ञान, श्रृंगार।';
    const mixed = 'Mera balance kitna hai? मेरा बैलेंस? என் இருப்பு?';

    for (final (name, text) in [
      ('Tamil', tamil),
      ('Hindi', hindi),
      ('mixed', mixed),
    ]) {
      testWidgets('$name long message wraps onto several lines', (
        tester,
      ) async {
        await tester.pumpWidget(
          _app(
            MessageBubble(
              message: ChatMessage(id: 'x', role: MessageRole.user, text: text),
            ),
          ),
        );
        // No RenderFlex overflow or other layout error.
        expect(tester.takeException(), isNull);

        final textFinder = find.text(text);
        final size = tester.getSize(textFinder);
        final bubbleWidth = 360 * 0.82;
        expect(size.width, lessThanOrEqualTo(bubbleWidth));

        final paragraph = tester.renderObject<RenderParagraph>(textFinder);
        expect(paragraph.didExceedMaxLines, isFalse);
        final lines = paragraph.getBoxesForSelection(
          TextSelection(baseOffset: 0, extentOffset: text.length),
        );
        final distinctTops = lines.map((b) => b.top.round()).toSet();
        if (name != 'mixed') {
          expect(distinctTops.length, greaterThan(1), reason: 'should wrap');
        }
        // Each line box is at least as tall as the glyphs need, so marks
        // above/below the line (Tamil vowel signs, Devanagari matras) are not
        // cut by the next line.
        for (final box in lines) {
          expect(box.bottom - box.top, greaterThanOrEqualTo(16));
        }
        expect(size.height, greaterThanOrEqualTo(lines.last.bottom - 0.5));
      });
    }

    testWidgets('Tamil fits at 2x text scale too', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.light,
          home: MediaQuery(
            data: const MediaQueryData(
              size: Size(360, 800),
              textScaler: TextScaler.linear(2),
            ),
            child: Scaffold(
              body: SingleChildScrollView(
                child: MessageBubble(
                  message: ChatMessage(
                    id: 'x',
                    role: MessageRole.user,
                    text: tamil,
                  ),
                ),
              ),
            ),
          ),
        ),
      );
      expect(tester.takeException(), isNull);
    });
  });

  group('LLM mode header', () {
    const body = {
      'requestId': 'r1',
      'decision': 'allow',
      'reasonCode': null,
      'maskedMessage': 'balance',
      'maskedEntities': <String>[],
      'reply': 'ok',
      'gatewayLatencyMs': 3,
    };

    test('known mode is kept, unknown or missing is null', () {
      expect(
        ChatReplyDto.fromJson(body, llmModeHeaderValue: 'ollama').llmMode,
        'ollama',
      );
      expect(
        ChatReplyDto.fromJson(body, llmModeHeaderValue: '<script>').llmMode,
        isNull,
      );
      expect(ChatReplyDto.fromJson(body).llmMode, isNull);
    });

    test('data source reads X-Kaval-LLM-Mode from the response', () async {
      final adapter = FakeAdapter(
        (_) => ResponseBody.fromString(
          '{"requestId":"r1","decision":"allow","reasonCode":null,'
          '"maskedMessage":"m","maskedEntities":[],"reply":"ok",'
          '"gatewayLatencyMs":3}',
          200,
          headers: {
            Headers.contentTypeHeader: [Headers.jsonContentType],
            'x-kaval-llm-mode': ['anthropic'],
          },
        ),
      );
      final dio = Dio(BaseOptions(baseUrl: 'http://test'))
        ..httpClientAdapter = adapter;
      final reply =
          await ChatRemoteDataSource(
            dio: dio,
            tokens: {DemoCustomer.customer1: 't'},
          ).sendMessage(
            customer: DemoCustomer.customer1,
            message: 'hi',
            inputMode: InputMode.text,
          );
      expect(reply.llmMode, 'anthropic');
    });

    testWidgets('"What the AI received" shows which LLM answered', (
      tester,
    ) async {
      final reply = ChatReplyDto.fromJson(body, llmModeHeaderValue: 'openai');
      await tester.pumpWidget(
        _app(
          MessageBubble(
            message: ChatMessage(
              id: 'a',
              role: MessageRole.assistant,
              text: 'ok',
              decision: Decision.allow,
              reply: reply,
            ),
          ),
        ),
      );
      await tester.tap(find.text('What the AI received'));
      await tester.pumpAndSettle();
      expect(find.textContaining('answeredBy'), findsOneWidget);
      expect(find.textContaining('openai'), findsOneWidget);
    });
  });
}
