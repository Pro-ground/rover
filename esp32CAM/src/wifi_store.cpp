// Arduino.h: core types and the serial port used to enter the network once.
#include <Arduino.h>
// Preferences: stores short settings in the ESP32 flash area that a normal upload leaves in place.
#include <Preferences.h>
// WiFi: the station radio that joins the router.
#include <WiFi.h>
// wifi_store.h: the two calls the camera sketch uses.
#include "wifi_store.h"

// strcmp / memset: compare the wipe command and overwrite the password buffer after use.
#include <cstring>

// 802.11 limits. The buffers include a trailing NUL, so one extra character means "too long".
static const size_t SSID_MAX = 32;
static const size_t PASS_MAX = 63;
static const size_t SSID_CAP = SSID_MAX + 1;
static const size_t PASS_CAP = PASS_MAX + 1;

// NVS namespace and keys. A key name can be at most 15 characters.
static const char *WIFI_NAMESPACE = "wifi";
static const char *SSID_KEY = "ssid";
static const char *PASS_KEY = "psk";
static const char *CLEAR_COMMAND = "wifi-clear";

// Overwrite a secret in memory. A plain memset can be deleted if the buffer is never read again.
static void wipe(char *secret, size_t length) {
  volatile char *cursor = secret;
  while (length > 0) {
    *cursor = 0;
    cursor++;
    length--;
  }
}

// Drop the saved network and reboot. The radio is only touched when it is already running,
// so a wipe typed during the first prompt does not start Wi-Fi just to clear it.
static void erase_saved_wifi_and_reboot() {
  Preferences store;
  if (store.begin(WIFI_NAMESPACE, false)) {
    store.clear();
    store.end();
  }
  if (WiFi.getMode() != WIFI_OFF) {
    WiFi.disconnect(true, true);
  }
  Serial.println("Saved Wi-Fi erased. Rebooting.");
  Serial.flush();
  delay(50);
  ESP.restart();
}

// Read one serial line into dest, without echoing it. Returns false when the line does not fit.
static bool read_line(char *dest, size_t capacity) {
  size_t used = 0;
  bool overflow = false;
  while (true) {
    while (!Serial.available()) {
      delay(20);
    }
    int raw = Serial.read();
    if (raw < 0) {
      continue;
    }
    char letter = static_cast<char>(raw);
    if (letter == '\r') {
      continue;
    }
    if (letter == '\n') {
      if (overflow) {
        wipe(dest, capacity);
        return false;
      }
      dest[used] = '\0';
      return true;
    }
    if (used + 1 >= capacity) {
      overflow = true;
      continue;
    }
    dest[used] = letter;
    used++;
  }
}

// Copy a previously saved network into the caller's buffers. False means the board must ask.
static bool load_saved(char *ssid, char *pass) {
  memset(ssid, 0, SSID_CAP);
  memset(pass, 0, PASS_CAP);

  Preferences store;
  if (!store.begin(WIFI_NAMESPACE, true)) {
    return false;
  }
  size_t ssid_stored = store.getString(SSID_KEY, ssid, SSID_CAP);
  size_t pass_stored = store.getString(PASS_KEY, pass, PASS_CAP);
  store.end();

  size_t ssid_length = strlen(ssid);
  size_t pass_length = strlen(pass);
  bool usable = ssid_stored > 0 && pass_stored > 0 && ssid_length >= 1 && ssid_length <= SSID_MAX
                && pass_length >= 8 && pass_length <= PASS_MAX;
  if (!usable) {
    wipe(pass, PASS_CAP);
    ssid[0] = '\0';
    return false;
  }
  return true;
}

// Write both values. A failed write leaves the caller to ask again instead of joining unsaved.
static bool save_credentials(const char *ssid, const char *pass) {
  Preferences store;
  if (!store.begin(WIFI_NAMESPACE, false)) {
    return false;
  }
  bool wrote = store.putString(SSID_KEY, ssid) > 0 && store.putString(PASS_KEY, pass) > 0;
  // A name saved without its password would join the wrong network on the next boot.
  if (!wrote) {
    store.clear();
  }
  store.end();
  return wrote;
}

// Block until the operator sends a network name and a WPA2 password that pass the length checks.
static void prompt_for_credentials(char *ssid, char *pass) {
  Serial.println("No Wi-Fi saved on this board.");
  Serial.println("Enter the network name, press Enter, then the password, and press Enter.");
  Serial.println("The password is not printed back. A line that is exactly wifi-clear cancels this entry.");

  while (true) {
    Serial.println("Network name:");
    if (!read_line(ssid, SSID_CAP)) {
      Serial.println("That name is too long. Use 1 to 32 characters.");
      continue;
    }
    if (strcmp(ssid, CLEAR_COMMAND) == 0) {
      Serial.println("Nothing is saved yet.");
      continue;
    }
    size_t ssid_length = strlen(ssid);
    if (ssid_length < 1 || ssid_length > SSID_MAX) {
      Serial.println("The network name must be 1 to 32 characters.");
      continue;
    }
    Serial.print("Network: ");
    Serial.println(ssid);

    Serial.println("Password:");
    if (!read_line(pass, PASS_CAP)) {
      Serial.println("That password is too long. Use 8 to 63 characters.");
      wipe(pass, PASS_CAP);
      continue;
    }
    if (strcmp(pass, CLEAR_COMMAND) == 0) {
      wipe(pass, PASS_CAP);
      Serial.println("Password entry cancelled.");
      continue;
    }
    size_t pass_length = strlen(pass);
    if (pass_length < 8 || pass_length > PASS_MAX) {
      wipe(pass, PASS_CAP);
      Serial.println("The password must be 8 to 63 characters.");
      continue;
    }
    if (!save_credentials(ssid, pass)) {
      wipe(pass, PASS_CAP);
      Serial.println("Could not store the network. Try again.");
      continue;
    }
    Serial.print("Password stored (");
    Serial.print(pass_length);
    Serial.println(" characters).");
    return;
  }
}

// Join the router. The local password buffer is wiped as soon as the radio has its own copy.
// persistent(false) keeps the Wi-Fi driver from writing a second copy of the password.
static void join_network(char *ssid, char *pass) {
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, pass);
  wipe(pass, PASS_CAP);

  Serial.print("Joining ");
  Serial.println(ssid);
  Serial.println("Send wifi-clear and press Enter to erase it and start over.");

  uint32_t spins = 0;
  while (WiFi.status() != WL_CONNECTED) {
    wifi_poll_clear_command();
    delay(50);
    spins++;
    if (spins % 10 == 0) {
      Serial.print(".");
    }
  }
  Serial.println();
  Serial.println("WiFi connected");
}

// Load or ask, then join. The password buffer does not outlive this function.
void wifi_connect_with_stored_credentials() {
  char ssid[SSID_CAP];
  char pass[PASS_CAP];
  if (!load_saved(ssid, pass)) {
    prompt_for_credentials(ssid, pass);
  }
  join_network(ssid, pass);
}

// Collect one serial line across calls. Only an exact wifi-clear line does anything.
void wifi_poll_clear_command() {
  static char line[sizeof("wifi-clear")];
  static size_t used = 0;
  static bool discard_rest = false;

  while (Serial.available()) {
    int raw = Serial.read();
    if (raw < 0) {
      return;
    }
    char letter = static_cast<char>(raw);
    if (letter == '\r') {
      continue;
    }
    if (letter == '\n') {
      line[used] = '\0';
      bool clear = !discard_rest && strcmp(line, CLEAR_COMMAND) == 0;
      used = 0;
      discard_rest = false;
      if (clear) {
        erase_saved_wifi_and_reboot();
      }
      continue;
    }
    if (discard_rest || used + 1 >= sizeof line) {
      discard_rest = true;
      used = 0;
      continue;
    }
    line[used] = letter;
    used++;
  }
}
