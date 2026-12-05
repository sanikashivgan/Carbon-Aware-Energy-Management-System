
# Model-Based Carbon-Aware Energy Management System

An intelligent energy monitoring and load optimization system using **ESP32, MATLAB/Simulink, and a Web-Based Dashboard** to monitor electricity consumption, estimate energy cost and carbon emissions, and manage electrical loads.

## Project Overview

The Carbon-Aware Energy Management System (EMS) aims to reduce unnecessary electricity consumption and promote energy-efficient operation.

The system combines ESP32-based hardware control, MATLAB/Simulink-based energy modelling, a Flask communication backend, and a web dashboard.

It provides four operating modes — NORMAL, SAVING, CARBON, and AUTO — to demonstrate different load management strategies.

## Project Objectives

- Monitor electrical parameters of connected loads.
- Measure voltage, current, and power.
- Estimate electrical energy consumption.
- Calculate electricity cost using a configurable tariff.
- Estimate carbon emissions using a grid emission factor.
- Implement four energy management modes.
- Control electrical loads through ESP32 and relay modules.
- Simulate energy management strategies using MATLAB/Simulink.
- Display energy and environmental information on a web dashboard.
- Promote efficient and carbon-aware electricity usage.

## Key Features

- ESP32-based load control.
- Relay-based switching of electrical loads.
- MATLAB/Simulink energy modelling.
- Flask-based communication bridge.
- Web-based monitoring dashboard.
- Energy consumption and cost estimation.
- Carbon emission estimation.
- Four operating modes.
- Hardware and simulation data-source support.
- Environmental monitoring interface.
- Graphical representation of energy and carbon data.

## Four Operating Modes

| Mode | Working | Purpose |
|---|---|---|
| NORMAL | Both configured loads operate normally. | Standard operation |
| SAVING | Selected loads are switched OFF to reduce electricity consumption. | Energy saving |
| CARBON | Load operation is controlled according to the configured grid carbon emission factor and carbon threshold. | Carbon reduction |
| AUTO | The system automatically applies its predefined load management policy. | Automatic energy management |

### 1. NORMAL Mode
Both configured electrical loads operate under normal conditions. This mode provides a baseline for comparing energy consumption.

### 2. SAVING Mode
The system reduces energy consumption by switching OFF selected loads while maintaining the required load operation.

### 3. CARBON Mode
The system considers the configured grid emission factor. When the carbon intensity exceeds the selected threshold, the predefined load management policy can reduce or restrict selected loads.

### 4. AUTO Mode
The system applies its predefined automatic load management strategy using configured operating conditions and control rules. The exact behaviour depends on the implemented control algorithm.

## System Architecture

```text
       Electrical Loads
              |
        Relay Module
              |
            ESP32
              |
       Wi-Fi Communication
              |
        Flask Backend
              |
       Web Dashboard
              |
     Monitoring and Control


       MATLAB / Simulink
              |
       Energy Simulation
              |
       Telemetry Gateway
              |
        Flask Backend
              |
       Web Dashboard
```

## Technologies Used

| Technology | Purpose |
|---|---|
| ESP32 | Hardware control and communication |
| MATLAB | Mathematical modelling |
| Simulink | Energy management simulation |
| Python | Backend development |
| Flask | API and communication bridge |
| HTML | Dashboard structure |
| CSS | Dashboard styling |
| JavaScript | Dashboard functionality |
| Chart.js | Data visualization |
| Git and GitHub | Version control |

## Hardware Components

- ESP32 development board
- Relay module
- INA226 / INA219 monitoring modules
- DHT22 temperature and humidity sensor
- OLED display
- 12V DC adapter
- DC motor / fan loads
- Buck converter
- Connecting wires and supporting components

**Note:** Actual sensor and hardware functionality depends on the final integrated hardware configuration.

## Energy and Carbon Calculations

### 1. Electrical Power

\[
P = V \times I
\]

### 2. Energy Consumption

\[
E(kWh) = \frac{P(W)\times t(hours)}{1000}
\]

### 3. Carbon Emission Estimation

\[
Carbon(gCO_2) = Energy(kWh)\times GridFactor(gCO_2/kWh)
\]

### 4. Electricity Cost

\[
Cost(INR) = Energy(kWh)\times Tariff(INR/kWh)
\]

The grid emission factor and electricity tariff are configurable parameters.

## Software Architecture

### ESP32 Firmware
Handles Wi-Fi communication and relay-based load control.

### Flask Backend
Provides API endpoints for authentication, monitoring, and load control.

### MATLAB/Simulink
Models electrical loads and calculates energy-related parameters.

### Web Dashboard
Displays electrical measurements, energy statistics, estimated carbon emissions, electricity cost, and operating mode controls.

### Telemetry Gateway
Forwards simulation telemetry to the backend when configured.

## Project Folder Structure

```text
Carbon-Aware-Energy-Management-System/
│
├── firmware/
│   └── CarbonAwareEMS/
│       └── CarbonAwareEMS.ino
│
├── web/
│   ├── index.html
│   ├── styles.css
│   └── app.js
│
├── matlab/
│   ├── build_ems_model.m
│   └── run_ems_simulation.m
│
├── images/
│   ├── dashboard 1.1.png
│   ├── dashboard1.2.png
│   ├── dashboard 1.3.png
│   ├── dashboard 1.4.png
│   ├── prototype 1.1.jpeg
│   └── prototype 1.2.jpeg
│
├── bridge.py
├── telemetry_gateway.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Dashboard Screenshots

### Energy Management Dashboard

![Dashboard Overview](images/dashboard%201.1.png)

### Dashboard Monitoring

![Dashboard Monitoring](images/dashboard1.2.png)

### Energy Analytics

![Energy Analytics ](images/dashboard%201.4.png)

### Energy Control Interface

![Energy  Controls](images/dashboard%201.3.png)

## Hardware Prototype

![Hardware Prototype](images/prototype%201.1.jpeg)

![Hardware Setup](images/prototype%201.2.jpeg)

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/sanikashivgan/Carbon-Aware-Energy-Management-System.git
```

### 2. Open Project Directory

```bash
cd Carbon-Aware-Energy-Management-System
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Configure the following variables:

- `EMS_DASHBOARD_USER`
- `EMS_DASHBOARD_PASSWORD`
- `EMS_SIM_KEY`
- `EMS_ESP32_URL`

Never commit actual credentials or passwords to GitHub.

### 5. Start Flask Backend

```bash
python bridge.py
```

### 6. Open Web Dashboard

Open `web/index.html` in a browser and configure the backend connection.

### 7. Run MATLAB/Simulink

Open MATLAB, navigate to the `matlab` directory, and execute:

```matlab
run_ems_simulation
```

Configure the backend URL and simulation key before starting the simulation.

## Applications

- Smart classrooms
- Laboratories
- Offices
- Small commercial buildings
- Smart building energy management
- Energy monitoring and research

## Future Scope

- Reliable real-time energy sensor integration.
- Occupancy-based automatic load management.
- Machine-learning-based energy prediction.
- Cloud-based monitoring.
- Multi-room energy management.
- Advanced carbon-aware optimization algorithms.
- Long-term energy usage analytics.

## Project Status

**Academic Prototype / Development Project**

This repository contains the project source code, ESP32 firmware, MATLAB scripts, backend, web dashboard, and prototype images.

End-to-end hardware and software integration must be validated on the actual setup before all features can be considered operational.

## License

This project is intended for academic and educational purposes. Add an appropriate open-source license before permitting reuse or redistribution.
