/*
 * ESP32 Feather V2 DAC and NeoPixel Control via Serial
 * 
 * This sketch:
 * 1. Uses the ESP32's DAC1 (GPIO25) to generate an analog voltage between 1.0V and 3.0V
 * 2. Controls the onboard NeoPixel LED with green color brightness corresponding to voltage
 * 3. Accepts voltage commands via Serial
 */

#include "driver/dac.h"
#include <Adafruit_NeoPixel.h>

// DAC channel definition
const dac_channel_t dacChannel = DAC_CHANNEL_1; // DAC1 is on GPIO25

// Min and max voltage parameters
const float minVoltage = 1.0; // Minimum output voltage
const float maxVoltage = 3.0; // Maximum output voltage

// ESP32 DAC reference voltage
const float dacRefVoltage = 3.3; // ESP32 reference voltage is 3.3V

// Calculated DAC values for desired voltage range
const int minDacValue = round((minVoltage / dacRefVoltage) * 255);
const int maxDacValue = round((maxVoltage / dacRefVoltage) * 255);

// Variable to store current DAC value
int currentDacValue = minDacValue;

// NeoPixel configuration
#define NEOPIXEL_PIN 0     // NeoPixel pin on Feather ESP32 V2
#define NEOPIXEL_COUNT 1   // Only one NeoPixel on the board

// Initialize NeoPixel
Adafruit_NeoPixel pixels(NEOPIXEL_COUNT, NEOPIXEL_PIN, NEO_GRB + NEO_KHZ800);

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
  updateNeoPixel(minVoltage);
  
  // Welcome message
  Serial.println("ESP32 Feather V2 DAC and NeoPixel Controller");
  Serial.println("------------------------------------------");
  Serial.println("Enter a value between 1.0 and 3.0 to set DAC output voltage");
  Serial.println("The NeoPixel will display green with brightness mapped to voltage");
  Serial.print("Current voltage: ");
  Serial.print(getDacVoltage(currentDacValue));
  Serial.println("V");
}

void loop() {
  // Check if data is available on serial
  if (Serial.available() > 0) {
    // Read input as float
    float requestedVoltage = Serial.parseFloat();
    
    // Clear any remaining characters in the buffer
    while (Serial.available() > 0) {
      Serial.read();
    }
    
    // Check if voltage is within range
    if (requestedVoltage >= minVoltage && requestedVoltage <= maxVoltage) {
      // Convert voltage to DAC value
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
  
  // Small delay to prevent CPU hogging
  delay(50);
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
