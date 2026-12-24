# Baby Cry Monitoring System

## Project Overview

This project is an IoT-based baby cry monitoring system developed to detect and monitor baby crying conditions using audio input and motion detection.

The system integrates an I2S microphone and PIR sensor with an ESP32. Audio data is processed using Python and Flask, while a fuzzy logic approach is used to analyze sound intensity and determine the monitoring status.

The processed results are then transmitted to the Blynk application for remote monitoring.

## Objectives

- Monitor baby crying conditions using sound intensity analysis.
- Detect movement using a PIR sensor.
- Process audio data using Python and Flask.
- Apply fuzzy logic for sound classification.
- Display monitoring results through the Blynk platform.

## Technologies & Components

- **Microcontroller:** ESP32
- **Audio Sensor:** I2S Microphone
- **Motion Sensor:** PIR Sensor
- **Programming:** Python, C++
- **Backend Framework:** Flask
- **Processing Method:** Fuzzy Logic
- **IoT Platform:** Blynk
- **Communication:** Blynk External API

## System Features

1. Audio signal acquisition using an I2S microphone.
2. Motion detection using a PIR sensor.
3. Sound amplitude analysis.
4. Fuzzy logic-based sound classification.
5. Data processing through Python and Flask.
6. Integration with Blynk for remote monitoring.

## System Implementation

The ESP32 collects audio signals from the I2S microphone and motion information from the PIR sensor.

The audio data is processed using Python and Flask. A fuzzy logic approach is applied to analyze sound amplitude and determine the corresponding monitoring condition.

The processed results are transmitted to Blynk through its API, allowing users to monitor the system remotely.

## Testing & Evaluation

System testing includes:

- I2S microphone audio acquisition.
- Sound amplitude measurement under different conditions.
- PIR motion detection.
- Fuzzy logic processing.
- Flask data processing.
- Blynk API communication and monitoring updates.

## Project Contribution

My involvement in this collaborative academic project included assisting with Blynk API integration, system communication troubleshooting, and testing monitoring data updates.

## Project Documentation

- System architecture
- Hardware implementation
- Audio processing workflow
- Fuzzy logic implementation
- Blynk monitoring interface
- System testing results

## Project Status

Academic Collaborative Project.

## Author

**Achmad Syarif Ridho**

[GitHub](https://github.com/syarifridho) | [LinkedIn](https://linkedin.com/in/achmad-syarif-ridho-82b3bb396)
