import 'dart:async';
import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kaval_ai/core/errors/failure.dart';
import 'package:kaval_ai/core/errors/result.dart';
import 'package:kaval_ai/features/chat/data/datasources/chat_remote_data_source.dart';
import 'package:kaval_ai/features/chat/data/repositories/chat_repository_impl.dart';
import 'package:kaval_ai/features/chat/domain/entities/cancel_signal.dart';
import 'package:kaval_ai/features/chat/domain/entities/chat_enums.dart';

import '../../../helpers/fake_adapter.dart';

const _ok = {
  'requestId': 'r1',
  'decision': 'block',
  'reasonCode': 'PROMPT_INJECTION',
  'maskedMessage': 'call [PHONE]',
  'maskedEntities': ['PHONE'],
  'reply': 'no',
  'gatewayLatencyMs': 12,
};

ChatRepositoryImpl _repo(FakeAdapter adapter) {
  final dio = Dio(BaseOptions(baseUrl: 'http://test'))
    ..httpClientAdapter = adapter;
  return ChatRepositoryImpl(
    ChatRemoteDataSource(
      dio: dio,
      tokens: {
        DemoCustomer.customer1: 'tok-1',
        DemoCustomer.customer2: 'tok-2',
      },
    ),
  );
}

Future<Result<dynamic>> _send(
  ChatRepositoryImpl r, {
  String message = '  hello  ',
  CancelSignal? cancel,
}) {
  return r.sendMessage(
    customer: DemoCustomer.customer2,
    message: message,
    inputMode: InputMode.voice,
    cancel: cancel,
  );
}

void main() {
  test(
    'success parses reply and sends trimmed body, bearer token, inputMode',
    () async {
      final adapter = FakeAdapter((_) => FakeAdapter.json(200, _ok));
      final result = await _send(_repo(adapter));

      final reply = (result as Success).value;
      expect(reply.decision, Decision.block);
      expect(reply.reasonCode, ReasonCode.promptInjection);
      expect(reply.maskedEntities, [MaskedEntity.phone]);
      expect(reply.gatewayLatencyMs, 12);

      final req = adapter.last!;
      expect(req.path, '/v1/chat');
      expect(req.headers['Authorization'], 'Bearer tok-2');
      expect(req.data, {'message': 'hello', 'inputMode': 'voice'});
    },
  );

  test('null reasonCode and empty entities parse', () async {
    final adapter = FakeAdapter(
      (_) => FakeAdapter.json(200, {
        ..._ok,
        'decision': 'allow',
        'reasonCode': null,
        'maskedEntities': <String>[],
      }),
    );
    final reply = ((await _send(_repo(adapter))) as Success).value;
    expect(reply.reasonCode, isNull);
    expect(reply.maskedEntities, isEmpty);
  });

  Future<Failure> failureFor(FakeAdapter a) async =>
      ((await _send(_repo(a))) as Err).failure;

  test('maps HTTP statuses', () async {
    Object err(String code) => {
      'error': {'code': code, 'message': 'msg'},
    };
    expect(
      await failureFor(FakeAdapter((_) => FakeAdapter.json(401, err('A')))),
      isA<UnauthorizedFailure>(),
    );
    final v = await failureFor(
      FakeAdapter((_) => FakeAdapter.json(422, err('V'))),
    );
    expect(v, isA<ValidationFailure>());
    expect((v as ValidationFailure).serverMessage, 'msg');
    expect(
      await failureFor(FakeAdapter((_) => FakeAdapter.json(503, err('S')))),
      isA<ServiceUnavailableFailure>(),
    );
    expect(
      await failureFor(FakeAdapter((_) => FakeAdapter.json(403, err('F')))),
      isA<ForbiddenFailure>(),
    );
    final u = await failureFor(
      FakeAdapter((_) => FakeAdapter.json(500, err('I'))),
    );
    expect((u as UnknownFailure).statusCode, 500);
  });

  test('maps timeouts, offline and socket errors', () async {
    DioException ex(DioExceptionType t, [Object? error]) => DioException(
      requestOptions: RequestOptions(path: '/v1/chat'),
      type: t,
      error: error,
    );

    expect(
      await failureFor(
        FakeAdapter((_) => throw ex(DioExceptionType.receiveTimeout)),
      ),
      isA<TimeoutFailure>(),
    );
    expect(
      await failureFor(
        FakeAdapter((_) => throw ex(DioExceptionType.connectionTimeout)),
      ),
      isA<TimeoutFailure>(),
    );
    expect(
      await failureFor(
        FakeAdapter((_) => throw ex(DioExceptionType.connectionError)),
      ),
      isA<OfflineFailure>(),
    );
    expect(
      await failureFor(
        FakeAdapter(
          (_) => throw ex(DioExceptionType.unknown, const SocketException('x')),
        ),
      ),
      isA<OfflineFailure>(),
    );
  });

  test('malformed or unknown-enum payload becomes UnknownFailure', () async {
    expect(
      await failureFor(FakeAdapter((_) => FakeAdapter.json(200, [1]))),
      isA<UnknownFailure>(),
    );
    expect(
      await failureFor(
        FakeAdapter(
          (_) => FakeAdapter.json(200, {..._ok, 'decision': 'maybe'}),
        ),
      ),
      isA<UnknownFailure>(),
    );
  });

  test('cancel signal cancels the request', () async {
    final gate = Completer<ResponseBody>();
    final adapter = FakeAdapter((_) => gate.future);
    final cancel = CancelSignal();
    final future = _send(_repo(adapter), cancel: cancel);
    await Future<void>.delayed(Duration.zero);
    cancel.cancel();
    final result = await future;
    expect((result as Err).failure, isA<CancelledFailure>());
  });
}
