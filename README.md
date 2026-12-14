# UR5 Sandwich Robot – Deli Project

## 1. Project Overview

This project implements an automated sandwich preparation and serving system using a Universal Robots UR5 robotic arm.

The system receives sandwich orders through MQTT, forwards them from a Raspberry Pi to a laptop over TCP, and uses the Universal Robots Dashboard Server to control the UR5 robot.

The robot executes two programs in sequence:

1. `deli.urp` – Prepares the sandwich and moves it to the serving position.
2. `deli_return_tray.urp` – Executes the tray return movement.

The laptop monitors program execution and sends the result back to the Raspberry Pi.

When the order is completed, the Raspberry Pi activates a green LED as a visual completion indicator and publishes the order status through MQTT to NAO. This provides two ways to indicate that the sandwich order is ready: a visual LED signal and a notification through NAO.

## 2. System Architecture

The system consists of four main components:

| Component      | Responsibility                                                                                                                  |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| NAO robot      | Sends sandwich orders through MQTT and receives order status updates.                                                           |
| Raspberry Pi 4 | Receives MQTT messages, forwards orders to the laptop over TCP, controls the status LED and publishes completion notifications. |
| Laptop         | Runs the TCP server and controls the UR5 robot through the Dashboard Server.                                                    |
| UR5 robot      | Executes the sandwich preparation and tray return programs.                                                                     |

### Communication Flow

```text
              NAO Robot
                  |
                  | MQTT
                  v
            Raspberry Pi
                  |
                  | TCP / JSON
                  v
                Laptop
                  |
                  | Dashboard Server
                  | TCP port 29999
                  v
                UR5 Robot
                  |
                  | Program execution
                  v
          Sandwich ready for serving
                  |
                  v
          Return tray program
                  |
                  v
                Laptop
                  |
                  | TCP / JSON response
                  v
            Raspberry Pi
                  |
           +------+------+
           |             |
           v             v
       Green LED      MQTT message
           |             |
           v             v
    Visual signal     NAO Robot
    Order ready       Order ready
```

## 3. Robot Execution Sequence

When a sandwich order is received, the following process takes place:

1. NAO publishes a sandwich order to the MQTT topic.
2. Raspberry Pi receives the order.
3. Raspberry Pi forwards the order to the laptop using a TCP connection.
4. Laptop validates the received JSON message.
5. Laptop connects to the UR5 Dashboard Server.
6. Laptop loads and starts `deli.urp`.
7. The laptop monitors the UR5 program state until execution finishes.
8. When the sandwich reaches the serving position, the laptop starts `deli_return_tray.urp`.
9. The laptop waits until the tray return program finishes.
10. Laptop sends a `completed` or `failed` response to Raspberry Pi.
11. When the order is completed, Raspberry Pi activates the green LED to indicate that the sandwich order has been completed.
12. Raspberry Pi publishes the completion status through MQTT to NAO.

The next order is processed after the current execution sequence has finished.

## 4. LED Status Indicator

A green LED connected to the Raspberry Pi provides an additional visual indication of a completed sandwich order.

The LED works alongside the notification sent to NAO through MQTT.

When the Raspberry Pi receives a successful completion response from the laptop:

- The green LED turns on.
- The LED remains on for the configured notification period.
- The LED turns off automatically.
- NAO receives the completion notification through MQTT.

The LED is intended to make the completed order visible without requiring the user to check NAO.

### Hardware

- Raspberry Pi 4
- 3 green LEDs
- 220 Ω resistor
- GPIO27 and GPIO22 pin connections

The LED is controlled using Python and the `gpiozero` library.

## 5. Network Configuration

The system uses separate network connections for communication between the laptop, Raspberry Pi and UR5 robot.

Current development network configuration:

| Device               | IP address       | Port    |
| -------------------- | ---------------- | ------- |
| Laptop (Wi-Fi)       | `192.168.1.116`  | `5000`  |
| Raspberry Pi         | `192.168.1.248`  | `5000`  |
| UR5 robot (Ethernet) | `192.168.100.10` | `29999` |

The Raspberry Pi and laptop communicate over Wi-Fi.

The UR5 robot is connected directly to the laptop through Ethernet.

### Configuration

Network settings and program paths are defined in `config.py`.

Example:

```python
LAPTOP_IP = "192.168.1.116"
RASPI_IP = "192.168.1.248"

UR_IP = "192.168.100.10"

UR_DASHBOARD_PORT = 29999
LAPTOP_PORT = 5000

PI_SERVER_HOST = "0.0.0.0"
PI_SERVER_PORT = 5000

UR_PROGRAM_PATH = "/programs/robotics2026/deli.urp"
RETURN_TRAY_PROGRAM_PATH = "/programs/robotics2026/deli_return_tray.urp"
```

Update the IP addresses and file paths if the network configuration or robot programs change.

## 6. Project Structure

```text
UR5_deli_side_project/
│
├── RaspberryPi/
│   ├── TESTING/
│   │   ├── button_led.py
│   │   ├── button_led_x3.py
│   │   ├── button_socket_connection.py
│   │   ├── button_socket_connection2.py
│   │   ├── button_test.py
│   │   ├── button_timer.py
│   │   └── tcp_client_test.py
│   │
│   ├── config.example.py
│   ├── led_controller.py
│   ├── led_controller_v2.py
│   ├── main.py
│   ├── mqtt_client.py
│   ├── publish_test.py
│   ├── requirements.txt
│   └── tcp_client.py
│
├── anniina_server_test.py
├── config.py
├── laptop_server.py
├── ur_dashboard.py
└── README.md
```

The `TESTING` directory contains separate test scripts developed during implementation. They are not required for normal system execution.

## 7. Software Requirements

### Raspberry Pi

- Raspberry Pi 4
- Python 3
- MQTT client library (`paho-mqtt`)
- TCP socket communication
- GPIO support (`gpiozero`)

Install the Python dependencies:

```bash
cd RaspberryPi

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

If the virtual environment is located in the project root instead of the RaspberryPi directory, activate it using the appropriate relative path.

Configure the MQTT broker connection and credentials in the appropriate configuration file.

### Laptop

- Python 3
- Network connection to Raspberry Pi
- Ethernet connection to UR5
- Access to the UR5 Dashboard Server

The laptop uses Python's built-in `socket` and `json` modules for TCP communication and JSON handling.

## 8. Running the System

The laptop TCP server must be running before the Raspberry Pi attempts to send an order.

### Step 1 – Start the Laptop Server

From the project root directory:

```
python laptop_server.py
```

The server listens for incoming TCP connections on port `5000`.

### Step 2 – Start the Raspberry Pi Application

On the Raspberry Pi:

```bash
source venv/bin/activate
python main.py
```

The Raspberry Pi application handles MQTT communication, order forwarding, completion notifications and LED control.

### Step 3 – Send a Sandwich Order

An example order payload:

```json
{
    "table": 1,
    "sandwich": 1
}
```

The order is forwarded to the laptop over TCP.

### Step 4 – Monitor Execution

The laptop terminal displays the received order and the execution status of both UR5 programs.

Example output:

```text
--- NEW SANDWICH ORDER ---
Table: 1
Sandwich: 1

Starting deli.urp program...

Sandwich is on serving position, ready for pickup...

Starting return tray program...

Return tray program completed! Ready for next order...
```

## 9. UR5 Dashboard Server

The laptop communicates with the UR5 robot using the Universal Robots Dashboard Server.

Default port:

```text
29999
```

The `ur_dashboard.py` module handles communication with the robot.

The Dashboard Server supports commands such as:

- `load` – Loads a robot program.
- `play` – Starts program execution.
- `stop` – Stops program execution.
- `programState` – Returns the current program state.
- `running` – Checks whether a program is running.

The laptop uses program-state monitoring to determine when each UR program has finished before starting the next one.

The robot programs must already be available on the UR5 controller in the configured directory.

## 10. Order Response

After processing the order, the laptop sends a JSON response to the Raspberry Pi.

Successful execution:

```json
{
    "table": 1,
    "sandwich": 1,
    "status": "completed"
}
```

Failed execution:

```json
{
    "table": 1,
    "sandwich": 1,
    "status": "failed"
}
```

The Raspberry Pi uses the response to determine whether to activate the LED and publish the order status through MQTT.

## 11. Development Challenges

Several technical challenges were encountered during the development and integration of the system.

### Network Communication

The Raspberry Pi and laptop communicate over Wi-Fi, while the UR5 is connected directly to the laptop through Ethernet.

Configuring communication between devices on different network interfaces required troubleshooting IP addresses, network routing and firewall settings.

Establishing a reliable TCP connection between the Raspberry Pi and laptop was an important part of the integration process.

### MQTT Integration

The system uses MQTT to exchange order information and completion notifications with NAO.

The MQTT client needed to handle incoming order messages, forward the correct payload and publish the appropriate completion status.

Managing broker credentials and keeping the MQTT connection available during operation were also important considerations.

### UR5 Program Execution

Controlling the UR5 through the Dashboard Server required implementing program loading, starting and execution-state monitoring.

An important challenge was ensuring that the second robot program does not start before the first program has finished.

The solution was to monitor the UR5 program state and execute the sandwich preparation and tray return programs sequentially.

### Raspberry Pi GPIO and LED Control

Controlling the LED through Python required configuring GPIO access and the appropriate software dependencies.

The Raspberry Pi virtual environment also required separate dependency installation and GPIO backend configuration.

The LED functionality was integrated into the order completion process so that it provides a visual indication alongside the MQTT notification to NAO.

## 12. Safety and Operational Notes

- The UR5 must be powered on and in an appropriate operational state before starting a program.
- The robot programs must be saved on the robot controller.
- The Dashboard Server must be accessible from the laptop.
- The robot's safety settings and workspace must be checked before execution.
- The emergency stop and protective stop functions must remain available.
- Program execution should be tested under supervision before autonomous operation.
- MQTT credentials and other sensitive configuration values must not be committed to the repository.

## 13. Development Status

The project integrates the NAO robot, Raspberry Pi, laptop and UR5 robotic arm into a single sandwich-ordering and preparation workflow.

The system includes:

- MQTT-based order communication.
- TCP communication between Raspberry Pi and laptop.
- UR5 control through the Dashboard Server.
- Sequential execution of sandwich preparation and tray return programs.
- Order completion reporting through MQTT.
- A Raspberry Pi-controlled green LED as an additional visual completion indicator.

The project has been developed as part of the OAMK robotics project
