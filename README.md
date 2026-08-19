# 🔥 AI-Based Fire Detection and Monitoring System

A real-time fire detection and monitoring system that combines **YOLOv8-based computer vision, a PyQt6 monitoring interface, FPGA-assisted verification, and automated notifications**.

The main focus of the project is to detect fire from live camera input using deep learning, visualize the system state through a desktop interface, and provide automated alerts when predefined fire conditions are satisfied.

## 🚀 Project Overview

The system analyzes live camera frames using a custom-trained **YOLOv8 fire detection model**.

When a fire is detected above the defined confidence threshold, the detection result is transmitted to the FPGA through UART. The FPGA can then verify the event using additional sensor information and control the alarm and relay/pump response.

At the same time, the PyQt6 application provides real-time monitoring of the entire system, while an **n8n-based notification workflow** can automatically send alerts through Telegram and e-mail.

## 🧠 AI & Computer Vision

The core of the system is a **YOLOv8 object detection model** trained specifically for fire detection.

### Dataset

A total of **4,526 images** were used:

| Dataset    |      Fire | Background |     Total |
| ---------- | --------: | ---------: | --------: |
| Training   |     1,756 |      1,400 |     3,156 |
| Validation |       510 |        400 |       910 |
| Test       |       280 |        180 |       460 |
| **Total**  | **2,546** |  **1,980** | **4,526** |

Background images were intentionally included to evaluate the model's behavior under non-fire conditions and reduce false-alarm tendencies. Data augmentation techniques such as brightness adjustment, HSV transformation, rotation, scaling, flipping, and mosaic augmentation were used during training.

### Model Performance

| Metric    |  Train | Validation |       Test |
| --------- | -----: | ---------: | ---------: |
| Precision | 88.60% |     90.82% |     86.32% |
| Recall    | 89.60% |     90.13% |     84.12% |
| mAP@50    | 93.60% |     90.11% | **83.81%** |
| mAP@50-95 | 69.90% |     65.67% | **60.03%** |

The results show that the model was able to learn fire-related visual features while maintaining useful performance on unseen test images.

### Training Analysis

The training and validation curves show decreasing localization and classification losses together with improving precision, recall, and mAP values throughout training.

The confusion matrix further evaluates correct fire detections, missed detections, and false positives. The reported results include **623 true-positive fire detections, 46 false negatives, and 74 false positives**.

## 🖥️ PyQt6 Monitoring Interface

A major component of the project is the custom-built **PyQt6 desktop monitoring application**.

The interface provides:

* Live camera feed
* YOLOv8 fire detection results
* Detection confidence
* FPGA connection status
* Security mode information
* Ambient temperature
* Smoke and temperature sensor status
* Alarm status
* Pump/relay status
* Real-time event logging
* Hardware telemetry monitoring

The PyQt6 interface receives telemetry from the FPGA and presents system information in real time, enabling both monitoring and debugging.

![Monitoring Interface](INTERFACE.png)

## 🔔 Automated Notification System

The project also includes an automated notification layer built with **n8n**.

When the required fire-detection conditions are satisfied, the notification workflow is triggered automatically.

### Notification Flow

```text
YOLOv8 Fire Detection
        ↓
Fire Verification
        ↓
      Webhook
        ↓
       n8n
      ↙   ↘
Telegram  Gmail
```

The workflow supports automated alarm notifications through **Telegram and e-mail**, allowing the system to provide remote alerts in addition to local monitoring. The report describes the notification subsystem as part of the real-time architecture.
![n8n Notification Workflow](n8n_Notification.png)

## ⚡ FPGA-Assisted Verification

The FPGA subsystem is used as a hardware-assisted decision and control layer.

The system combines:

* YOLOv8 fire detection
* MQ-2 smoke sensor
* NTC temperature sensor

These inputs are evaluated according to configurable security modes. The FPGA can activate the alarm and relay-controlled pump when the required conditions are satisfied.

Communication between Python and the FPGA is implemented using **UART at 9600 bps**. Fire-detection commands are transmitted from the software layer to the FPGA, while telemetry data is sent back to the monitoring interface. The experiments reported stable bidirectional communication.

![FPGA Hardware](fpga.jpeg)

## 🏗️ System Architecture

```text
                 ┌──────────────────┐
                 │   Live Camera    │
                 └────────┬─────────┘
                          ↓
                 ┌──────────────────┐
                 │     YOLOv8       │
                 │ Fire Detection   │
                 └────────┬─────────┘
                          ↓
                 ┌──────────────────┐
                 │  PyQt6 Interface │
                 │ Real-Time Monitor│
                 └───────┬──────────┘
                         ↓
                    UART 9600 bps
                         ↓
                 ┌──────────────────┐
                 │   Basys 3 FPGA   │
                 │ Hybrid Decision  │
                 └────────┬─────────┘
                          ↓
                  Alarm / Relay / Pump

                 Notification Layer
                          ↓
                       Webhook
                          ↓
                         n8n
                       ↙     ↘
                  Telegram   Gmail
```

## 🛠️ Technologies

### Artificial Intelligence

* Python
* PyTorch
* YOLOv8
* OpenCV
* NumPy

### User Interface & Monitoring

* PyQt6
* Real-time telemetry visualization
* Event logging
* Serial communication

### Embedded / FPGA

* Basys 3
* Verilog
* UART
* MQ-2 Smoke Sensor
* NTC Temperature Sensor
* Relay / Water Pump

### Automation & Notifications

* n8n
* Telegram
* Gmail
* Webhook

## 📁 Project Structure

```text
Smart-Fire-Detection-YOLO-FPGA/
│
├── Data/
├── Kodlar/
├── Output video/
├── final_rapor.pdf
├── fpga.jpeg
├── INTERFACE.png
└── n8n_Notification.png
```

## 🎯 Project Highlights

* Custom **YOLOv8 fire detection model**
* Real-time computer vision
* **4,526-image** fire/background dataset
* PyQt6-based monitoring dashboard
* Real-time FPGA telemetry
* UART communication at 9600 bps
* Hybrid camera + sensor verification
* Automated Telegram and Gmail notifications
* Relay and water-pump control

## 🎓 Project Context

This project was developed as a **graduation project in Electrical and Electronics Engineering** with a focus on **Artificial Intelligence, Computer Vision, Real-Time Monitoring, FPGA Integration, and Automation**.

## 👨‍💻 Author

**Berkan Tunçel**

Electrical and Electronics Engineering

**Interests:**
Artificial Intelligence • Computer Vision • Machine Learning • Deep Learning • Real-Time AI Systems
