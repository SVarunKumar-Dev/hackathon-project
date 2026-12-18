# Kaval AI mobile app (Flutter, Android first)

Chat client for the Kaval AI gateway: text and push-to-talk voice (Tamil, Hindi, English),
allow/block/review badges, and a "What the AI received" panel showing the masked message.

## Configure

```bash
cp env/example.json env/dev.json     # env/*.json is git-ignored except example.json
```

`env/dev.json`:

```json
{
  "BASE_URL": "http://10.0.2.2:8000",
  "CUSTOMER_TOKEN_1": "<KAVAL_CUSTOMER_TOKEN_1 from backend/.env>",
  "CUSTOMER_TOKEN_2": "<KAVAL_CUSTOMER_TOKEN_2 from backend/.env>"
}
```

- Emulator: `http://10.0.2.2:8000`. Real phone: `http://<laptop-IP>:8000` on the same hotspot.
- These are demo tokens, not real authentication. Plain HTTP is allowed in debug builds only.

## Run and build

```bash
flutter pub get
flutter run --dart-define-from-file=env/dev.json
flutter build apk --debug --dart-define-from-file=env/dev.json
adb install -r build/app/outputs/flutter-apk/app-debug.apk
```

If `BASE_URL` or a token is missing, the app shows a **"Gateway configuration missing"**
screen. It never falls back to fake replies on its own.

Offline UI work only (no gateway, canned replies, "Demo mode" banner):

```bash
flutter run --dart-define=USE_FAKE_REPO=true
```

## Test

```bash
flutter analyze
flutter test
```

## Notes

- Messages are limited to 1000 Unicode code points, the same unit the gateway validates.
- Voice is **off by default** (mic greyed out, "Voice coming soon"). Build with
  `--dart-define=VOICE_ENABLED=true` to turn it on.
- Voice: the transcript is added to the input box for editing and is never sent automatically.
  A message is sent as `inputMode: voice` only while the transcript is still in the text.
- Retry is offered for offline, timeout, 503 and other server errors, but not for 401, 403 or 422.
- Nothing is logged or stored on the device; requests and speech recognition stop on dispose.
- The device speech service may send audio to a remote service before masking. Use dummy
  numbers only and say so in the demo.
