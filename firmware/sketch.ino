#include <WiFi.h>
#include <PubSubClient.h>
#include <ESP32Servo.h>
#include "logic.h"

static const int GAS=34, BUZZ=25, RED=26, GREEN=27, SERVO_PIN=18, RESET=4;
static const char* MQTT_TOPIC="gasguard/amani-7f3k/status";
static const char* MQTT_HOST="broker.hivemq.com";
static const int MQTT_PORT=1883;

struct Msg { int state; int raw; };
static QueueHandle_t statusQueue=nullptr;
static Servo valve;

static void applyOutputs(State state) {
  digitalWrite(RED, state != SAFE ? HIGH : LOW);
  digitalWrite(GREEN, state == SAFE ? HIGH : LOW);
  if (state == ALARM) tone(BUZZ, 2000);
  else if (state == FAULT) tone(BUZZ, 500);
  else noTone(BUZZ);
  // Simulation convention only: 0 degrees closed, 90 degrees open.
  valve.write(state == SAFE ? 90 : 0);
}

void alarmTask(void*) {
  Detector detector;
  for (;;) {
    const int raw=analogRead(GAS);
    const State state=detector.update(raw, digitalRead(RESET)==LOW);
    applyOutputs(state);
    const Msg message={static_cast<int>(state),raw};
    xQueueOverwrite(statusQueue,&message);
    vTaskDelay(pdMS_TO_TICKS(200));
  }
}

// Network work is lower priority and never makes the alarm wait for MQTT.
void networkTask(void*) {
  WiFiClient transport;
  PubSubClient mqtt(transport);
  mqtt.setServer(MQTT_HOST,MQTT_PORT);
  WiFi.begin("Wokwi-GUEST","",6);
  Msg message;
  int lastState=-1;
  unsigned long lastSent=0;
  const char* names[]={"SAFE","ALARM","FAULT"};
  for (;;) {
    if (WiFi.status()==WL_CONNECTED && !mqtt.connected()) {
      const String clientId="gasguard-"+String(static_cast<uint32_t>(ESP.getEfuseMac()),HEX);
      mqtt.connect(clientId.c_str());
    }
    if (mqtt.connected()) mqtt.loop();
    if (WiFi.status()==WL_CONNECTED && mqtt.connected() &&
        xQueuePeek(statusQueue,&message,0) &&
        (message.state!=lastState || millis()-lastSent>=5000)) {
      char payload[64];
      snprintf(payload,sizeof(payload),"{\"state\":\"%s\",\"raw\":%d}",
               names[message.state],message.raw);
      if (mqtt.publish(MQTT_TOPIC,payload)) {
        lastState=message.state;
        lastSent=millis();
      }
    }
    vTaskDelay(pdMS_TO_TICKS(250));
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(BUZZ,OUTPUT); pinMode(RED,OUTPUT); pinMode(GREEN,OUTPUT);
  pinMode(RESET,INPUT_PULLUP); pinMode(GAS,INPUT);
  // Keep outputs in fault/closed condition until stable valid readings arrive.
  digitalWrite(RED,HIGH); digitalWrite(GREEN,LOW); tone(BUZZ,500);
  valve.attach(SERVO_PIN); valve.write(0);
  statusQueue=xQueueCreate(1,sizeof(Msg));
  if (statusQueue==nullptr) for (;;) delay(1000);
  if (xTaskCreate(alarmTask,"alarm",4096,nullptr,3,nullptr)!=pdPASS)
    for (;;) delay(1000);
  // Network task failure does not stop local detection.
  xTaskCreate(networkTask,"network",8192,nullptr,1,nullptr);
}

void loop() { vTaskDelay(portMAX_DELAY); }
