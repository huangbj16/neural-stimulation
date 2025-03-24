/*
 * ESP32 Feather V2 DAC, NeoPixel, and Stimulation Control via Serial
 * 
 * This sketch:
 * 1. Uses the ESP32's DAC1 (GPIO25) to generate an analog voltage between 1.0V and 3.0V
 * 2. Controls the onboard NeoPixel LED with green color brightness corresponding to voltage
 * 3. Accepts commands via Serial:
 *    - "volt XXX" to set output voltage (XXX between 1.0V and 3.0V)
 *    - "freq YYY" to set stimulation frequency (YYY between 1Hz and 2000Hz)
 *    - "start" to run stimulation for 1 second on GPIO12 at the set frequency
 */

#include "driver/dac.h"
#include <Adafruit_NeoPixel.h>
#include <BLEDevice.h>
#include <BLEUtils.h>
#include <BLEServer.h>
#include <BLEClient.h>

#define SERVICE_UUID        "f10016f6-542b-460a-ac8b-bbb0b2010599"
#define CHARACTERISTIC_UUID "f22535de-5375-44bd-8ca9-d0ea9ff9e410"
bool deviceConnected = false;

// DAC channel definition
const dac_channel_t dacChannel = DAC_CHANNEL_1; // DAC1 is on GPIO25
// Min and max voltage parameters
const float minVoltage = 0.0; // Minimum output voltage
const float maxVoltage = 3.0; // Maximum output voltage
// ESP32 DAC reference voltage
const float dacRefVoltage = 3.3; // ESP32 reference voltage is 3.3V
// Calculated DAC values for desired voltage range
const int minDacValue = round((minVoltage / dacRefVoltage) * 255);
const int maxDacValue = round((maxVoltage / dacRefVoltage) * 255);
// Variable to store current DAC value
int currentDacValue = minDacValue;
int currentVoltage;

// NeoPixel configuration
#define NEOPIXEL_PIN 0     // NeoPixel pin on Feather ESP32 V2
#define NEOPIXEL_COUNT 1   // Only one NeoPixel on the board
// Initialize NeoPixel
Adafruit_NeoPixel pixels(NEOPIXEL_COUNT, NEOPIXEL_PIN, NEO_GRB + NEO_KHZ800);

// Stimulation control
#define STIM_PIN 12        // GPIO12 for stimulation control
const int minFrequency = 1;    // Minimum stimulation frequency in Hz
const int maxFrequency = 2500; // Maximum stimulation frequency in Hz
int stimFrequency = 100;   // Default stimulation frequency in Hz

// String to store incoming serial data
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
      Serial.println(BLEDevice::toString().c_str());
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
  // Initialize serial communication
  Serial.begin(115200);
  
  // Initialize DAC
  dac_output_enable(dacChannel);
  // Set initial DAC value
  dac_output_voltage(dacChannel, currentDacValue);
  
  // Initialize NeoPixel
  pixels.begin();
  pixels.clear();
  // Set initial NeoPixel based on starting voltage
  currentVoltage = minVoltage;
  updateNeoPixel(currentVoltage);
  
  // Initialize stimulation pin as output and set to LOW
  pinMode(STIM_PIN, OUTPUT);
  digitalWrite(STIM_PIN, LOW);
  
  // Welcome message
  Serial.println("ESP32 Feather V2 DAC, NeoPixel, and Stimulation Controller");
  Serial.println("------------------------------------------------------");
  Serial.println("Available commands:");
  Serial.println("  volt XXX - Set DAC output voltage (1.0 to 3.0V)");
  Serial.println("  freq YYY - Set stimulation frequency (1 to 2000Hz)");
  Serial.println("  start - Run stimulation for 1 second at set frequency");
  Serial.println();
  Serial.print("Current voltage: ");
  Serial.print(getDacVoltage(currentDacValue));
  Serial.println("V");
  Serial.print("Current frequency: ");
  Serial.print(stimFrequency);
  Serial.println("Hz");

  //BLE setup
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

// Process command based on input string
void processCommand() {
  inputString.trim(); // Remove leading/trailing whitespace
  
  if (inputString.startsWith("volt ")) {
    // Extract voltage value
    float requestedVoltage = inputString.substring(5).toFloat();
    setVoltage(requestedVoltage);
  }
  else if (inputString.startsWith("freq ")) {
    // Extract frequency value
    int requestedFrequency = inputString.substring(5).toInt();
    setFrequency(requestedFrequency);
  }
  else if (inputString == "start") {
    // Run stimulation
    runStimulation();
  }
  else {
    // Unknown command
    Serial.println("Unknown command. Available commands:");
    Serial.println("  volt XXX - Set DAC output voltage (1.0 to 3.0V)");
    Serial.println("  freq YYY - Set stimulation frequency (1 to 2000Hz)");
    Serial.println("  start - Run stimulation for 1 second at set frequency");
  }
}

// Set DAC voltage
void setVoltage(float requestedVoltage) {
  // Check if voltage is within range
  if (requestedVoltage >= minVoltage && requestedVoltage <= maxVoltage) {
    // Convert voltage to DAC value
    currentVoltage = requestedVoltage;
    currentDacValue = voltageToDacValue(requestedVoltage);
    
    // Update DAC output
    dac_output_voltage(dacChannel, currentDacValue);
    
    // Update NeoPixel based on voltage
    updateNeoPixel(requestedVoltage);
    
    // Report back
    Serial.print("Setting voltage to: ");
    Serial.print(requestedVoltage);
    Serial.print("V (DAC value: ");
    Serial.print(currentDacValue);
    Serial.print(", Green intensity: ");
    Serial.print(voltageToNeoPixelValue(requestedVoltage));
    Serial.println(")");
  } else {
    // Report error if voltage is out of range
    Serial.print("Invalid voltage. Please enter a value between ");
    Serial.print(minVoltage);
    Serial.print(" and ");
    Serial.print(maxVoltage);
    Serial.println("V");
  }
}

// Set stimulation frequency
void setFrequency(int requestedFrequency) {
  if (requestedFrequency >= minFrequency && requestedFrequency <= maxFrequency) {
    stimFrequency = requestedFrequency;
    Serial.print("Setting frequency to: ");
    Serial.print(stimFrequency);
    Serial.println("Hz");
  } else {
    Serial.print("Invalid frequency. Please enter a value between ");
    Serial.print(minFrequency);
    Serial.print(" and ");
    Serial.print(maxFrequency);
    Serial.println("Hz");
  }
}

// Run stimulation for 1 second at the set frequency
void runStimulation() {
  Serial.print("Starting stimulation at ");
  Serial.print(stimFrequency);
  Serial.println("Hz for 1 second");

  // change color to indicate activation
  pixels.setPixelColor(0, pixels.Color(127, 0, 0));
  pixels.show();
  
  // Calculate timing for the requested frequency
  unsigned long periodMicros = 1000000 / stimFrequency;  // Period in microseconds
  unsigned long halfPeriodMicros = periodMicros / 2;     // Half period for 50% duty cycle
  unsigned long startTime = millis();
  unsigned long endTime = startTime + 1000;  // Run for 1 second
  
  // Running high precision timing loop
  while (millis() < endTime) {
    // Set pin HIGH
    digitalWrite(STIM_PIN, HIGH);
    
    // Wait for half period
    delayMicroseconds(halfPeriodMicros);
    
    // Set pin LOW
    digitalWrite(STIM_PIN, LOW);
    
    // Wait for half period
    delayMicroseconds(halfPeriodMicros);
  }
  
  // Ensure pin is LOW when complete
  digitalWrite(STIM_PIN, LOW);
  Serial.println("Stimulation complete");
  updateNeoPixel(currentVoltage);
}

// Helper function to convert voltage to DAC value
int voltageToDacValue(float voltage) {
  // Constrain input voltage to specified range
  float constrainedVoltage = constrain(voltage, minVoltage, maxVoltage);
  
  // Map voltage to DAC value
  return round((constrainedVoltage / dacRefVoltage) * 255);
}

// Helper function to get actual voltage from DAC value
float getDacVoltage(int dacValue) {
  return (dacValue / 255.0) * dacRefVoltage;
}

// Helper function to convert voltage to NeoPixel green value (0-255)
uint8_t voltageToNeoPixelValue(float voltage) {
  // Constrain input voltage to specified range
  float constrainedVoltage = constrain(voltage, minVoltage, maxVoltage);
  
  // Map voltage from 1.0-3.0V to 0-255 for green intensity
  return round(map(constrainedVoltage * 100, minVoltage * 100, maxVoltage * 100, 0, 255));
}

// Helper function for float mapping (Arduino map() only works with integers)
float map(float x, float in_min, float in_max, float out_min, float out_max) {
  return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min;
}

// Update NeoPixel color based on voltage
void updateNeoPixel(float voltage) {
  uint8_t greenValue = voltageToNeoPixelValue(voltage);
  
  // Set NeoPixel to green with intensity based on voltage (R=0, G=variable, B=0)
  pixels.setPixelColor(0, pixels.Color(0, greenValue, 0));
  pixels.show();
}
