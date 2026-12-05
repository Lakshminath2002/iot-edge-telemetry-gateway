# IoT Edge Telemetry Gateway & DSP Pipeline

A multi-threaded Python edge gateway that simulates UART binary framing from a 3.3V microcontroller, validates packet integrity via CRC-8 checksums, applies real-time digital signal filtering, and exposes live health metrics over a REST API.

## System Architecture
1. **Hardware Protocol Layer (`hardware_sim.py`):** Packs big-endian binary frames (`0xAA` header, sensor ID, float32 telemetry, CRC-8 checksum, `0x55` footer) and injects simulated EMI bit-flips and voltage spikes.
2. **DSP & Fault Engine (`signal_processor.py`):** Implements an Exponential Moving Average (EMA) low-pass filter to attenuate high-frequency ADC noise while flagging 3.3V rail over-voltage and thermal excursions.
3. **Persistence Layer (`database.py`):** Thread-safe SQLite storage using mutex locks (`threading.Lock`) to prevent race conditions between the acquisition thread and HTTP server.
4. **REST API (`main.py`):** Zero-dependency HTTP server exposing `/health` (packet drop & CRC error counters) and `/telemetry` (filtered sensor history).

## Quick Start
```bash
python main.py
