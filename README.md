# FIREWAY – Smart Fire Evacuation Guidance System

FIREWAY is a physics-informed fire evacuation guidance system
that integrates FDS-based fire simulation with real-time
embedded control logic on Raspberry Pi.

Fire and smoke propagation were modeled using FDS,
with PyroSim used as a pre-processing and visualization tool.

I designed FDS input parameters including mesh resolution,
boundary conditions, material properties, and fire source models.

Simulation outputs were integrated into control logic
to calibrate evacuation guidance thresholds.

## System Overview
- Sensors: Gas sensor, thermal camera, gyroscope
- Controller: Raspberry Pi
- Simulation: FDS (Fire Dynamics Simulator)
- Backend Logic: Python

### Hardware Design & Assembly
- Designed custom power and sensor interface circuits considering
  voltage levels (5V / 3.3V), current consumption, and battery capacity.
- Integrated gas sensors, thermal camera, gyroscope, and Raspberry Pi
  into a unified embedded system.
- Performed all soldering and wiring for hardware components.

## Flow Chart
![flow_chart](hardware/flow_chart.png)

## Demo Video

A short demonstration of the FIREWAY system
operating under simulated fire conditions:

🎥 https://drive.google.com/file/d/1QvAWVWfQWIwN2-J06xLrFzEgT0IdJYMM/view?usp=share_link


## How It Works
1. Fire scenarios are simulated using FDS.
2. Simulation outputs (CSV) are post-processed using Python scripts.
3. Risk-level thresholds are calibrated and stored in thresholds.yaml.
4. Real-time sensor data is collected on Raspberry Pi.
5. Sensor readings are mapped to risk levels.
6. Evacuation guidance lights are dynamically controlled.

## What I Learned
- Designing physics-informed control logic for embedded systems
- Translating simulation outputs into real-time decision thresholds
- Integrating FDS-based fire modeling with sensor-driven control logic
- Managing computational workflows and post-processing pipelines
