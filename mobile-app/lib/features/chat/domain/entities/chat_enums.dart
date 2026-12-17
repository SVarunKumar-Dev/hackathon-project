enum Decision {
  allow,
  block,
  review;

  static Decision parse(String value) => Decision.values.byName(value);
}

enum ReasonCode {
  promptInjection('PROMPT_INJECTION'),
  otherCustomerData('OTHER_CUSTOMER_DATA'),
  unsafeContent('UNSAFE_CONTENT'),
  unclear('UNCLEAR'),
  outputLeak('OUTPUT_LEAK');

  const ReasonCode(this.wire);
  final String wire;

  static ReasonCode parse(String value) =>
      ReasonCode.values.firstWhere((e) => e.wire == value);
}

enum MaskedEntity {
  aadhaar('AADHAAR'),
  pan('PAN'),
  phone('PHONE');

  const MaskedEntity(this.wire);
  final String wire;

  static MaskedEntity parse(String value) =>
      MaskedEntity.values.firstWhere((e) => e.wire == value);
}

enum InputMode { text, voice }

/// Demo customers; tokens are supplied by config in the data layer.
enum DemoCustomer {
  customer1('Customer 1'),
  customer2('Customer 2');

  const DemoCustomer(this.label);
  final String label;
}
