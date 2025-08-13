#include "driver/dac.h"
#include <Adafruit_NeoPixel.h>
#include <BLEDevice.h>
#include <BLEUtils.h>
#include <BLEServer.h>
#include <BLEClient.h>

#define SERVICE_UUID        "f10016f6-542b-460a-ac8b-bbb0b2010599"
#define CHARACTERISTIC_UUID "f22535de-5375-44bd-8ca9-d0ea9ff9e410"
bool deviceConnected = false;

const dac_channel_t dacChannel = DAC_CHANNEL_1;
const float minVoltage = 0.0;
const float maxVoltage = 3.0;
const float dacRefVoltage = 3.3;
const int minDacValue = round((minVoltage / dacRefVoltage) * 255);
const int maxDacValue = round((maxVoltage / dacRefVoltage) * 255);
int currentDacValue = minDacValue;
float currentVoltage;

#define NEOPIXEL_PIN 0
#define NEOPIXEL_COUNT 1
Adafruit_NeoPixel pixels(NEOPIXEL_COUNT, NEOPIXEL_PIN, NEO_GRB + NEO_KHZ800);

// Dual stimulation pins
#define STIM_PIN1 12
#define STIM_PIN2 27
const int minFrequency = 1;
const int maxFrequency = 2500;
int stimFrequency1 = 100;
int stimFrequency2 = 100;

String inputString = "";
boolean stringComplete = false;

class MyCharacteristicCallbacks: public BLECharacteristicCallbacks {
    void onWrite(BLECharacteristic *pCharacteristic) {
      inputString = pCharacteristic->getValue();
      Serial.print("receive new BLE command: ");
      Serial.println(inputString);
      stringComplete = true;
    }
};

class MyServerCallbacks: public BLEServerCallbacks {
    void onConnect(BLEServer* pServer, esp_ble_gatts_cb_param_t *param) {
      Serial.println("connected!");
      char bda_str[18];
      sprintf(bda_str, "%02X:%02X:%02X:%02X:%02X:%02X", param->connect.remote_bda[0], param->connect.remote_bda[1], param->connect.remote_bda[2], param->connect.remote_bda[3], param->connect.remote_bda[4], param->connect.remote_bda[5]);
      Serial.println("Device connected with Address: " + String(bda_str));
      pServer->updateConnParams(param->connect.remote_bda, 0, 0, 0, 100);
      deviceConnected = true;
    }

    void onDisconnect(BLEServer* pServer) {
      Serial.println("disconnected!");
      delay(500);
      deviceConnected = false;
      BLEDevice::startAdvertising();
    }
};

void setup() {
  Serial.begin(115200);

  dac_output_enable(dacChannel);
  dac_output_voltage(dacChannel, currentDacValue);

  pixels.begin();
  pixels.clear();
  currentVoltage = minVoltage;
  updateNeoPixel(currentVoltage);

  pinMode(STIM_PIN1, OUTPUT);
  pinMode(STIM_PIN2, OUTPUT);
  digitalWrite(STIM_PIN1, LOW);
  digitalWrite(STIM_PIN2, LOW);

  Serial.println("ESP32 Feather V2 DAC, NeoPixel, and Dual Stimulation Controller");
  Serial.println("------------------------------------------------------");
  Serial.println("Available commands:");
  Serial.println("  volt XXX  - Set DAC output voltage (0.0 to 3.0V)");
  Serial.println("  freq1 YYY - Set stimulation frequency for GPIO12");
  Serial.println("  freq2 YYY - Set stimulation frequency for GPIO27");
  Serial.println("  start     - Run stimulation on both pins for 1 second");
  Serial.println();
  Serial.print("Current voltage: ");
  Serial.print(getDacVoltage(currentDacValue));
  Serial.println("V");
  Serial.print("Current frequency1: ");
  Serial.print(stimFrequency1);
  Serial.println("Hz");
  Serial.print("Current frequency2: ");
  Serial.print(stimFrequency2);
  Serial.println("Hz");

  BLEDevice::init("ESP32-S3 Pulse Generator");
  BLEServer *pServer = BLEDevice::createServer();
  pServer->setCallbacks(new MyServerCallbacks());
  BLEDevice::setMTU(128);
  BLEService *pService = pServer->createService(SERVICE_UUID);
  BLECharacteristic *pCharacteristic = pService->createCharacteristic(
                                         CHARACTERISTIC_UUID,
                                         BLECharacteristic::PROPERTY_READ |
                                         BLECharacteristic::PROPERTY_WRITE
                                       );
  pCharacteristic->setValue("0");
  pCharacteristic->setCallbacks(new MyCharacteristicCallbacks());
  pService->start();

  BLEAdvertising *pAdvertising = BLEDevice::getAdvertising();
  pAdvertising->addServiceUUID(SERVICE_UUID);
  pAdvertising->setScanResponse(true);
  BLEDevice::startAdvertising();
}

void loop() {
  if(stringComplete){
    processCommand();
    stringComplete = false;
  }
  delay(50);
}

void processCommand() {
  inputString.trim();

  if (inputString.startsWith("volt ")) {
    float requestedVoltage = inputString.substring(5).toFloat();
    setVoltage(requestedVoltage);
  }
  else if (inputString.startsWith("freq1 ")) {
    int requestedFrequency = inputString.substring(6).toInt();
    setFrequency(1, requestedFrequency);
  }
  else if (inputString.startsWith("freq2 ")) {
    int requestedFrequency = inputString.substring(6).toInt();
    setFrequency(2, requestedFrequency);
  }
  else if (inputString == "start") {
    runStimulation();
  }
  else {
    Serial.println("Unknown command. Available commands:");
    Serial.println("  volt XXX  - Set DAC output voltage (0.0 to 3.0V)");
    Serial.println("  freq1 YYY - Set stimulation frequency for GPIO12");
    Serial.println("  freq2 YYY - Set stimulation frequency for GPIO27");
    Serial.println("  start     - Run stimulation on both pins for 1 second");
  }
}

void setVoltage(float requestedVoltage) {
  if (requestedVoltage >= minVoltage && requestedVoltage <= maxVoltage) {
    currentVoltage = requestedVoltage;
    currentDacValue = voltageToDacValue(requestedVoltage);
    dac_output_voltage(dacChannel, currentDacValue);
    updateNeoPixel(requestedVoltage);
    Serial.print("Setting voltage to: ");
    Serial.print(requestedVoltage);
    Serial.print("V (DAC value: ");
    Serial.print(currentDacValue);
    Serial.print(", Green intensity: ");
    Serial.print(voltageToNeoPixelValue(requestedVoltage));
    Serial.println(")");
  } else {
    Serial.print("Invalid voltage. Please enter a value between ");
    Serial.print(minVoltage);
    Serial.print(" and ");
    Serial.print(maxVoltage);
    Serial.println("V");
  }
}

void setFrequency(int channel, int requestedFrequency) {
  if (requestedFrequency >= minFrequency && requestedFrequency <= maxFrequency) {
    if (channel == 1) stimFrequency1 = requestedFrequency;
    else if (channel == 2) stimFrequency2 = requestedFrequency;

    Serial.print("Setting frequency");
    Serial.print(channel);
    Serial.print(" to: ");
    Serial.print(requestedFrequency);
    Serial.println("Hz");
  } else {
    Serial.print("Invalid frequency for channel ");
    Serial.print(channel);
    Serial.print(". Please enter a value between ");
    Serial.print(minFrequency);
    Serial.print(" and ");
    Serial.print(maxFrequency);
    Serial.println("Hz");
  }
}

void runStimulation() {
  Serial.print("Starting dual stimulation for 1 second: ");
  Serial.print("Pin12 @ ");
  Serial.print(stimFrequency1);
  Serial.print("Hz, Pin27 @ ");
  Serial.print(stimFrequency2);
  Serial.println("Hz");

  pixels.setPixelColor(0, pixels.Color(127, 0, 0));
  pixels.show();

  unsigned long startMicros = micros();
  unsigned long durationMicros = 1000000;

  unsigned long period1 = 1000000 / stimFrequency1;
  unsigned long half1 = period1 / 2;
  unsigned long nextToggle1 = startMicros;

  unsigned long period2 = 1000000 / stimFrequency2;
  unsigned long half2 = period2 / 2;
  unsigned long nextToggle2 = startMicros;

  bool state1 = false;
  bool state2 = false;

  while (micros() - startMicros < durationMicros) {
    unsigned long now = micros();

    if (now >= nextToggle1) {
      state1 = !state1;
      digitalWrite(STIM_PIN1, state1);
      nextToggle1 += half1;
    }

    if (now >= nextToggle2) {
      state2 = !state2;
      digitalWrite(STIM_PIN2, state2);
      nextToggle2 += half2;
    }
  }

  digitalWrite(STIM_PIN1, LOW);
  digitalWrite(STIM_PIN2, LOW);
  Serial.println("Stimulation complete");
  updateNeoPixel(currentVoltage);
}

int voltageToDacValue(float voltage) {
  float constrainedVoltage = constrain(voltage, minVoltage, maxVoltage);
  return round((constrainedVoltage / dacRefVoltage) * 255);
}

float getDacVoltage(int dacValue) {
  return (dacValue / 255.0) * dacRefVoltage;
}

uint8_t voltageToNeoPixelValue(float voltage) {
  float constrainedVoltage = constrain(voltage, minVoltage, maxVoltage);
  return round(map(constrainedVoltage * 100, minVoltage * 100, maxVoltage * 100, 0, 255));
}

float map(float x, float in_min, float in_max, float out_min, float out_max) {
  return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min;
}

void updateNeoPixel(float voltage) {
  uint8_t greenValue = voltageToNeoPixelValue(voltage);
  pixels.setPixelColor(0, pixels.Color(0, greenValue, 0));
  pixels.show();
}
