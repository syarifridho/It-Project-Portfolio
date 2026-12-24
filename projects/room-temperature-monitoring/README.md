# Room Temperature Monitoring System

## Project Overview

This project is an IoT-based room temperature and humidity monitoring system developed using ESP32 and various sensors and electronic components.

The system monitors environmental conditions and integrates several input and output components to provide monitoring, alerts, and automatic ventilation control.

## Objectives

- Monitor room temperature and humidity in real time.
- Detect human presence using a PIR motion sensor.
- Provide visual and audible alerts based on system conditions.
- Control a DC fan through a MOSFET-based circuit.
- Integrate monitoring data with the Blynk platform.

## Technologies & Components

- **Microcontroller:** ESP32 DevKitC V4
- **Temperature & Humidity Sensor:** DHT22
- **Motion Sensor:** PIR HC-SR501
- **Display:** LCD 16x2 I2C
- **Actuators:** DC Fan, Active Buzzer
- **Indicators:** Red LED and Green LED
- **Fan Driver:** MOSFET Module
- **IoT Platform:** Blynk
- **Development Environment:** Arduino IDE

## System Features

1. Real-time temperature and humidity monitoring.
2. Motion detection using PIR HC-SR501.
3. Temperature status indicators using LEDs.
4. Audible alerts through an active buzzer.
5. DC fan control using a MOSFET circuit.
6. Remote monitoring through the Blynk application.

## System Implementation

The ESP32 collects temperature and humidity readings from the DHT22 sensor and processes motion detection data from the PIR sensor.

The system uses an LCD to display monitoring information, while LEDs and a buzzer provide status indicators and alerts. A DC fan is controlled through a MOSFET driver circuit.

Monitoring data is also integrated with Blynk for remote access.

## Testing & Evaluation

The project includes component testing and system integration to verify:

- Temperature and humidity sensor readings.
- PIR motion detection.
- LCD display functionality.
- LED and buzzer responses.
- DC fan control through the MOSFET circuit.
- Blynk communication and monitoring.

## Project Documentation

- Hardware implementation
- Circuit diagrams
- Sensor and actuator testing
- System integration

## Project Status

Completed – Academic Project.

## Author

**Achmad Syarif Ridho**

[GitHub](https://github.com/syarifridho) | [LinkedIn](https://linkedin.com/in/achmad-syarif-ridho-82b3bb396)
