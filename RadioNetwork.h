#ifndef WEBRADIO_RADIONETWORK_H
#define WEBRADIO_RADIONETWORK_H
#include <WiFi.h>
#include "Config.h"
#include "StationStore.h"
class RadioNetwork {
public:
  void begin() {
    WiFi.setHostname(stationStore.hostname().c_str());
    WiFi.mode(WIFI_STA);
    WiFi.setSleep(false);
    WiFi.setAutoReconnect(true);
    // Search all channels before choosing an AP (useful with mesh/repeaters).
    WiFi.setScanMethod(WIFI_ALL_CHANNEL_SCAN);
    WiFi.setSortMethod(WIFI_CONNECT_AP_BY_SIGNAL);
    WiFi.begin(Config::WIFI_SSID, Config::WIFI_PASSWORD);
    lastAttempt_ = millis();
  }
  void update(uint32_t now) {
    const bool online = connected();
    if (online) {
      // Give auto-reconnect a full retry interval after a later disconnection.
      lastAttempt_ = now;
      if (!wasConnected_) {
        Serial.printf("[WLAN] verbunden: RSSI %ld dBm, Kanal %ld\n",
                      long(WiFi.RSSI()), long(WiFi.channel()));
      }
    } else {
      if (wasConnected_) Serial.println("[WLAN] Verbindung verloren");
      if (uint32_t(now - lastAttempt_) >= Config::WIFI_RETRY_MS) {
        lastAttempt_ = now;
        WiFi.reconnect();
      }
    }
    wasConnected_ = online;
  }
  bool connected() const { return WiFi.status() == WL_CONNECTED; }
private:
  uint32_t lastAttempt_ = 0;
  bool wasConnected_ = false;
};


#endif

