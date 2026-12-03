// Firmware-in-the-loop simulator for the light rig: compiles this repo's arduino_driver.ino against a
// tiny Arduino API shim. Serial is a pseudo-terminal (like the board's USB serial port), pin 9 PWM drives a
// simulated LED and A0 reads a simulated photoresistor divider. Usage: arduino_sim PORT_LINK LOG_FILE STATE_DIR
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <string>
#include <random>
#include <chrono>
#include <ctime>
#include <thread>
#include <fcntl.h>
#include <pty.h>
#include <termios.h>
#include <unistd.h>
#include <poll.h>
#include <sys/stat.h>

static int g_fd = -1; static FILE *g_log = nullptr; static std::string g_state;
static int g_led = 0;                       // PWM duty 0..255 on pin 9
static std::mt19937 rng(12345);
static double now_s() { using namespace std::chrono; return duration<double>(steady_clock::now().time_since_epoch()).count(); }
static double t0 = now_s();
static void logf(const char *fmt, ...) { va_list ap; va_start(ap, fmt);
  timespec ts; clock_gettime(CLOCK_REALTIME, &ts); tm lt; localtime_r(&ts.tv_sec, &lt);
  char b[32]; strftime(b, sizeof b, "%H:%M:%S", &lt); fprintf(g_log, "%s.%03ld ", b, ts.tv_nsec / 1000000); vfprintf(g_log, fmt, ap); fputc('\n', g_log); fflush(g_log); va_end(ap); }

#define OUTPUT 1
#define A0 14
static void pinMode(int, int) {}
static void analogWrite(int pin, int v) { if (pin == 9 && v != g_led) { logf("LED %d -> %d", g_led, v); g_led = v; } }
static bool fault() { struct stat st; return stat((g_state + "/fault_sensor_power").c_str(), &st) == 0; }
// Photoresistor (GL5528-like) in a divider with a 10k resistor from A0 to GND, LDR from 5V to A0.
static int analogRead(int pin) {
  if (pin != A0) return 0;
  std::normal_distribution<double> noise(0.0, 1.0);
  if (fault()) {                            // hidden fault: the sensor's 5V jumper is out, so A0 floats low
    std::uniform_int_distribution<int> fl(0, 6); return fl(rng);
  }
  double lux = 18.0 + 260.0 * std::pow(g_led / 255.0, 1.1);   // ambient + LED at a fixed short distance
  double r_ldr = 30000.0 * std::pow(lux / 10.0, -0.7);
  double v = 1023.0 * 10000.0 / (10000.0 + r_ldr) + noise(rng) * (2.0 + 0.004 * g_led);
  return std::max(0, std::min(1023, (int)std::lround(v)));
}
struct SerialShim {
  void begin(long) {}
  int available() { pollfd p{g_fd, POLLIN, 0}; return poll(&p, 1, 20) > 0 && (p.revents & POLLIN) ? 1 : 0; }
  size_t readBytesUntil(char term, char *buf, size_t n) {   // Arduino semantics: 1 s timeout, terminator dropped
    size_t i = 0; double start = now_s();
    while (i < n && now_s() - start < 1.0) {
      char c; pollfd p{g_fd, POLLIN, 0};
      if (poll(&p, 1, 50) <= 0) continue;
      if (read(g_fd, &c, 1) != 1) continue;
      if (c == term) break; buf[i++] = c;
    }
    return i;
  }
  void w(const std::string &s) { if (::write(g_fd, s.data(), s.size()) < 0) {} }
  void print(const char *s) { w(s); } void print(int v) { w(std::to_string(v)); }
  void println(const char *s) { w(std::string(s) + "\r\n"); } void println(int v) { w(std::to_string(v) + "\r\n"); }
} Serial;

#include "../arduino_driver/arduino_driver.ino"

int main(int argc, char **argv) {
  if (argc != 4) { fprintf(stderr, "usage: arduino_sim PORT_LINK LOG STATE_DIR\n"); return 2; }
  g_log = fopen(argv[2], "a"); g_state = argv[3];
  int master, slave; char name[128];
  termios tio{}; cfmakeraw(&tio);
  if (openpty(&master, &slave, name, &tio, nullptr) != 0) { perror("openpty"); return 1; }
  unlink(argv[1]); if (symlink(name, argv[1]) != 0) { perror("symlink"); return 1; }
  g_fd = master;
  logf("BOOT port=%s", name);
  setup();
  for (;;) loop();
}
