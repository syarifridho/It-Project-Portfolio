# IoT Weather Monitoring & Weather Prediction System

## Project Overview

This project was developed as my undergraduate thesis to design an IoT-based weather monitoring and prediction system that supports traditional rice-drying activities.

The system collects environmental data through multiple sensors connected to an ESP32 and uses a Machine Learning model to predict weather conditions 30 minutes ahead.

## Objectives

- Monitor environmental conditions relevant to traditional rice drying.
- Collect real-time weather data using IoT sensors.
- Predict weather conditions to support rice-drying decisions.

## Technologies Used

- **Microcontroller:** ESP32
- **Programming:** Python, C++ (Arduino IDE)
- **Machine Learning:** Random Forest
- **Sensors:** Temperature, humidity, atmospheric pressure, light intensity, and rainfall sensors
- **Data Platform:** ThingSpeak
- **Notification:** Telegram Bot

## System Features

1. Environmental data collection using ESP32 and integrated sensors.
2. Data transmission and storage through ThingSpeak.
3. Weather condition prediction using Random Forest.
4. Prediction categories: Sunny, Cloudy, and Rainy.
5. Weather notifications through Telegram.

## Machine Learning Model

The Random Forest algorithm is used to predict weather conditions 30 minutes ahead.

The prediction model uses collected sensor data and derived features to classify future weather conditions into three categories:

- Sunny
- Cloudy
- Rainy

Model performance is evaluated using classification metrics and a confusion matrix.

## System Architecture

*System architecture diagram will be added here.*

## Project Documentation

- System architecture
- Hardware implementation
- Sensor testing
- Machine learning evaluation
- System testing and results

## Project Status

Completed – Undergraduate Thesis Project.

## Author

**Achmad Syarif Ridho**  
Informatics Graduate

[GitHub](https://github.com/syarifridho) | [LinkedIn](https://linkedin.com/in/achmad-syarif-ridho-82b3bb396)
