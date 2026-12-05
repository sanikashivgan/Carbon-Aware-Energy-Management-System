
# Model-Based Carbon-Aware Energy Management System

## Project Overview

The Model-Based Carbon-Aware Energy Management System is an IoT-based project designed to monitor and manage electrical loads while estimating energy consumption, electricity cost, and carbon emissions.

The system integrates an ESP32 microcontroller, relay-based load control, MATLAB/Simulink simulation, a Python Flask backend, and a web-based dashboard.

It aims to demonstrate how intelligent load management and carbon-aware decision-making can help reduce unnecessary electricity consumption.

## Project Objectives

- Monitor and manage connected electrical loads.
- Control electrical appliances using an ESP32 and relay module.
- Simulate energy consumption using MATLAB/Simulink.
- Estimate electricity costs based on energy consumption and tariff.
- Estimate carbon emissions using a configurable grid emission factor.
- Display system information through a web dashboard.
- Demonstrate Normal, Saving, and Auto operating modes.

## Technologies Used

| Technology | Purpose |
|---|---|
| ESP32 | Microcontroller and Wi-Fi communication |
| Relay Module | Electrical load switching |
| MATLAB/Simulink | Energy management modelling and simulation |
| Python | Backend communication and processing |
| Flask | API and server |
| HTML | Dashboard structure |
| CSS | Dashboard design |
| JavaScript | Dashboard interaction |
| INA219 / INA226 | Electrical measurement sensors, subject to hardware integration and validation |

## System Architecture

1. ESP32 communicates with the connected hardware and backend.
2. Relay modules control the connected electrical loads.
3. MATLAB/Simulink models and simulates energy management decisions.
4. Python Flask handles backend communication and telemetry.
5. The web dashboard displays system status, energy data, cost, and estimated carbon emissions.

## Operating Modes

- **NORMAL:** Operates loads according to normal operating conditions.
- **SAVING:** Demonstrates energy-saving load management.
- **AUTO:** Uses the implemented automatic control logic to manage loads.

Actual hardware switching depends on the firmware, relay configuration, and successful hardware integration.

## Energy and Carbon Calculations

Energy consumption:

Energy (kWh) = Power (W) × Time (hours) / 1000

Electricity cost:

Cost (₹) = Energy (kWh) × Electricity Tariff (₹/kWh)

Estimated carbon emissions:

Carbon Emissions (g CO₂) = Energy (kWh) × Grid Emission Factor (g CO₂/kWh)

The tariff and grid emission factor are configurable assumptions and should be updated according to the selected electricity provider and applicable emissions data.

## Project Structure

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
│
├── bridge.py
├── telemetry_gateway.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/sanikashivgan/Carbon-Aware-Energy-Management-System.git
cd Carbon-Aware-Energy-Management-System
```

### 2. Create a Python Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Hardware and Simulation Setup

- Connect the ESP32 and relay module according to the verified circuit.
- Upload the firmware using Arduino IDE.
- Open the MATLAB scripts in MATLAB.
- Run the model-building and simulation scripts.

### 5. Start the Backend and Dashboard

The backend startup commands and dashboard access instructions will be added after the final backend files are configured.

## Applications

- Smart classrooms
- Educational energy management systems
- Smart buildings
- IoT-based load management
- Energy efficiency demonstrations
- Carbon emission awareness

## Future Scope

- Reliable real-time current and voltage measurement.
- Occupancy-based automatic load management.
- Integration with live electricity tariff data.
- Improved optimization algorithms.
- Cloud-based monitoring and analytics.
- Integration with renewable energy sources.

## Project Disclaimer

This is an academic project and demonstration system. Energy savings and carbon reductions depend on the implemented control logic, validated measurements, hardware configuration, and operating conditions.
