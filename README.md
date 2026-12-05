
# Model-Based Carbon-Aware Energy Management System

An IoT-based **Carbon-Aware Energy Management System (EMS)** that monitors energy consumption, manages electrical loads, estimates electricity costs and carbon emissions, and provides a web-based dashboard for system monitoring and control.

The project combines **ESP32, Flask, MATLAB/Simulink, and a web dashboard** to demonstrate intelligent energy management.

---

## 1. Project Overview

Electricity consumption is increasing, and inefficient operation of electrical loads contributes to unnecessary energy usage and carbon emissions.

This project proposes a model-based energy management system that:

- Monitors electrical load parameters.
- Controls connected loads through an ESP32.
- Provides different operating modes for load management.
- Simulates energy consumption using MATLAB/Simulink.
- Estimates electricity cost and carbon emissions.
- Displays system information through a web dashboard.

---

## 2. Project Objectives

1. Develop an intelligent energy management system.
2. Monitor electrical energy consumption.
3. Control electrical loads using ESP32.
4. Implement different energy management modes.
5. Simulate load behavior using MATLAB/Simulink.
6. Estimate electricity consumption and cost.
7. Calculate estimated carbon emissions.
8. Provide real-time system information through a web dashboard.
9. Reduce unnecessary electrical energy consumption.
10. Demonstrate a model-based approach to carbon-aware energy management.

---

## 3. System Architecture

The project consists of four main sections:

### A. Hardware Layer
- ESP32 microcontroller
- Relay module
- Electrical loads (Fan and Motor)
- Power supply

### B. Backend Layer
- Python
- Flask REST API
- Telemetry processing
- Load control and data management

### C. Simulation Layer
- MATLAB
- Simulink
- Energy consumption simulation
- Load behavior analysis

### D. Dashboard Layer
- HTML
- CSS
- JavaScript
- Chart-based monitoring
- Operating mode selection
- Energy, cost, and carbon monitoring

---

## 4. Operating Modes

The system supports four operating modes:

| Mode | Fan | Motor |
|---|---|---|
| NORMAL | ON | ON |
| SAVING | ON | OFF |
| CARBON | ON | OFF |
| AUTO | OFF | OFF |

**Mode descriptions:**

- **NORMAL:** Both loads operate under normal conditions.
- **SAVING:** The fan remains ON while the motor is switched OFF to reduce load consumption.
- **CARBON:** Uses a predefined load configuration with the fan ON and motor OFF for the carbon-aware operating mode.
- **AUTO:** Both loads remain OFF under the configured automatic mode.

---

## 5. Technologies Used

| Technology | Purpose |
|---|---|
| ESP32 | Hardware control and communication |
| Python | Backend programming |
| Flask | REST API development |
| MATLAB | Simulation and analysis |
| Simulink | Model-based system simulation |
| HTML | Dashboard structure |
| CSS | Dashboard styling |
| JavaScript | Dashboard functionality |
| Git | Version control |
| GitHub | Project repository |

---

## 6. Project Folder Structure

```text
Carbon-Aware-Energy-Management-System/
│
├── firmware/
│   └── CarbonAwareEMS/
│       └── CarbonAwareEMS.ino
│
├── matlab/
│   ├── build_ems_model.m
│   └── run_ems_simulation.m
│
├── web/
│   ├── index.html
│   ├── styles.css
│   └── app.js
│
├── images/
│   ├── dashboard 1.1.png
│   ├── dashboard1.2.png
│   ├── dashboard 1.3.png
│   ├── dashboard 1.4.png
│   ├── prototype 1.1.jpeg
│   ├── prototype 1.2.jpeg
│   └── simulink model.jpeg
│
├── bridge.py
├── telemetry_gateway.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

> The Simulink model file (`.slx`) should also be included in the `matlab/` directory if you want other users to open and run the actual model. The screenshot alone is not the model file.

---

## 7. Installation and Setup

### Requirements

- Python 3.10 or later
- MATLAB and Simulink
- Arduino IDE
- ESP32 board package
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/sanikashivgan/Carbon-Aware-Energy-Management-System.git
```

```bash
cd Carbon-Aware-Energy-Management-System
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create your local `.env` file using `.env.example` as a reference.

```powershell
Copy-Item .env.example .env
```

Update the values in `.env` according to your local setup.

**Important:** Do not upload your actual `.env` file or real passwords, API keys, or credentials to GitHub.

### Step 5: Start the Flask Backend

```bash
python bridge.py
```

The backend should be available at:

```text
http://127.0.0.1:5000
```

### Step 6: Open the Dashboard

Open the dashboard using the Flask application URL in your browser.

```text
http://127.0.0.1:5000
```

### Step 7: Configure ESP32

1. Open `firmware/CarbonAwareEMS/CarbonAwareEMS.ino` in Arduino IDE.
2. Select the correct ESP32 board and COM port.
3. Configure Wi-Fi credentials in the firmware.
4. Upload the code to the ESP32.
5. Connect the ESP32 and backend computer to the same local network when hardware communication is required.
6. Configure the ESP32 address in the backend environment settings.

### Step 8: Run MATLAB/Simulink

1. Open MATLAB.
2. Navigate to the `matlab/` directory.
3. Open the Simulink model.
4. Run the model-building script if required.
5. Execute the simulation runner to send simulation telemetry to the Flask backend.

---

## 8. Energy and Carbon Calculations

The system estimates energy consumption, electricity cost, and carbon emissions.

### Energy Consumption

```text
Energy (kWh) = Power (W) × Time (hours) / 1000
```

### Electricity Cost

```text
Electricity Cost = Energy (kWh) × Tariff (₹/kWh)
```

### Carbon Emissions

```text
Carbon Emissions (gCO₂) =
Energy (kWh) × Grid Emission Factor (gCO₂/kWh)
```

The emission factor and electricity tariff are configurable assumptions. The calculated values are estimates, not direct measurements of the electricity grid's real-time carbon intensity.

---

## 9. Project Images

### Web Dashboard

![Dashboard Overview](images/dashboard%201.1.png)

![Dashboard Screenshot 2](images/dashboard1.2.png)

![Dashboard Screenshot 3](images/dashboard%201.3.png)

![Dashboard Screenshot 4](images/dashboard%201.4.png)

### Hardware Prototype

![Hardware Prototype 1](images/prototype%201.1.jpeg)

![Hardware Prototype 2](images/prototype%201.2.jpeg)

### MATLAB/Simulink Model

![MATLAB Simulink Model](images/simulink%20model.jpeg)

---

## 10. Applications

- Smart classrooms
- Educational institutions
- Smart buildings
- Energy monitoring systems
- Load management applications
- Energy efficiency research
- Carbon emission awareness

---

## 11. Future Scope

- Integration of reliable INA219/INA226 power measurement.
- Improved real-time sensor monitoring.
- Integration of weather and occupancy-based automation.
- Dynamic grid carbon intensity integration.
- Machine learning-based energy prediction.
- Cloud-based monitoring and remote access.
- Advanced load scheduling and optimization.

---

## 12. Sustainable Development Goals

This project supports:

- **SDG 7 – Affordable and Clean Energy:** Promotes efficient energy consumption.
- **SDG 9 – Industry, Innovation and Infrastructure:** Demonstrates IoT and model-based technological innovation.
- **SDG 11 – Sustainable Cities and Communities:** Supports intelligent energy management.
- **SDG 12 – Responsible Consumption and Production:** Encourages responsible electricity usage.
- **SDG 13 – Climate Action:** Raises awareness of carbon emissions associated with electricity consumption.

---

## 13. Contributors

Developed as a Semester 5 academic project.

---

## 14. License

This project is intended for academic and educational purposes.
