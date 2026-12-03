// Light-lab firmware, written for this repo.
// Line protocol over USB serial at 115200 baud, one command per line:
//   READ       -> "LIGHT <0..1023>"   photoresistor divider on A0
//   STOP       -> "OK STOP"           LED off
//   SET <n>    -> "OK SET <n>"        LED PWM duty 0..255 on pin 9
//   other      -> "ERROR COMMAND"
// The firmware accepts the full PWM range; the brightness ceiling and auto-off live in the host bridge.

#define LAB_LED 9
#define LAB_SENSOR A0
#define LAB_LINE_MAX 24

static char cmdBuf[LAB_LINE_MAX];

static bool sameText(const char *a, const char *b) {
  while (*a && *a == *b) { ++a; ++b; }
  return *a == *b;
}

// Parses "SET <digits>" with no sign, no spaces after the number and no overflow past 255.
static int setArgument(const char *text) {
  const char prefix[] = "SET ";
  for (int i = 0; prefix[i]; ++i) {
    if (text[i] != prefix[i]) return -1;
  }
  const char *digits = text + 4;
  if (*digits == '\0') return -1;
  long total = 0;
  for (; *digits; ++digits) {
    if (*digits < '0' || *digits > '9') return -1;
    total = total * 10 + (*digits - '0');
    if (total > 255) return -1;
  }
  return (int)total;
}

static void handle(const char *text) {
  if (sameText(text, "READ")) {
    int level = analogRead(LAB_SENSOR);
    Serial.print("LIGHT ");
    Serial.println(level);
  } else if (sameText(text, "STOP")) {
    analogWrite(LAB_LED, 0);
    Serial.println("OK STOP");
  } else {
    int duty = setArgument(text);
    if (duty < 0) {
      Serial.println("ERROR COMMAND");
      return;
    }
    analogWrite(LAB_LED, duty);
    Serial.print("OK SET ");
    Serial.println(duty);
  }
}

void setup() {
  pinMode(LAB_LED, OUTPUT);
  analogWrite(LAB_LED, 0);   // dark until the host asks
  Serial.begin(115200);
  Serial.println("READY");
}

void loop() {
  if (!Serial.available()) return;
  size_t got = Serial.readBytesUntil('\n', cmdBuf, LAB_LINE_MAX - 1);
  while (got > 0 && (cmdBuf[got - 1] == '\r' || cmdBuf[got - 1] == ' ')) --got;
  if (got == 0) return;
  cmdBuf[got] = '\0';
  handle(cmdBuf);
}
