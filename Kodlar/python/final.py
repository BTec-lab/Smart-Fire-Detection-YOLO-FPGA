import sys
import cv2
import serial
import serial.tools.list_ports
import numpy as np
import time
import requests
import os

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QVBoxLayout, QHBoxLayout, QGroupBox, QComboBox, QPushButton
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QFont
from ultralytics import YOLO


# ============================================================
# 1. SYSTEM SETTINGS
# ============================================================

MODEL_PATH = "best.pt"

# GUI ve FPGA tetiklemesi için kullanılan YOLO eşiği.
# Bu mevcut çalışma mantığını bozmaz: 0.30 üzeri tespit ekranda gösterilir ve FPGA'ya 1 gönderilir.
DETECTION_CONF_THRESHOLD = 0.30

# n8n için yeni eklenen güvenlik kuralı.
# Bildirim göndermek için confidence en az %50 olmalı.
N8N_CONF_THRESHOLD = 0.50

# n8n bildirimi için 3 ardışık başarılı tespit istenir.
# Bu sadece n8n'e özeldir, FPGA/GUI yangın algılama kuralını değiştirmez.
N8N_REQUIRED_DETECTIONS = 3

# Aynı yangında mail/Telegram spamını önlemek için 40 saniye beklenir.
ALARM_INTERVAL = 40

# FPGA UART ayarı.
BAUD_RATE = 9600

# FPGA'ya çok sık '1' göndermemek için kısa sınır.
UART_SEND_INTERVAL = 0.20

# Kamera bir anlığına yangını kaçırırsa arayüz hemen normale dönmesin diye kullanılır.
FIRE_STATE_HOLD_TIME = 1.5


# ============================================================
# 2. n8n SETTINGS
# ============================================================

WEBHOOK_URL = "https://berkan0801.app.n8n.cloud/webhook/0ebc1e1d-c9e2-4830-ad5f-233d6d249ece"
LOCATION_URL = "https://maps.app.goo.gl/6V7cEW5arriHopUo6"
IMAGE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "fire_detection_frame.jpg"
)

# ============================================================
# 3. COLOR PALETTE
# ============================================================

COLORS = {
    "background": "#1e1e1e",
    "card": "#2b2b2b",
    "card_dark": "#222222",
    "border": "#444444",
    "primary": "#3498db",
    "success": "#2ecc71",
    "warning": "#f39c12",
    "danger": "#e74c3c",
    "danger_dark": "#c0392b",
    "text": "#ecf0f1",
    "muted": "#bdc3c7",
    "led_off": "#555555"
}


# ============================================================
# 4. CAMERA + YOLO + n8n THREAD
# ============================================================

class VideoThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray)
    fire_detected_signal = pyqtSignal(bool)
    n8n_status_signal = pyqtSignal(str)
    n8n_check_signal = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.model = YOLO(MODEL_PATH)
        self._run_flag = True
        self.last_alarm_time = 0
        self.n8n_detection_count = 0

    def run(self):
        cap = cv2.VideoCapture(0)

        while self._run_flag:
            ret, frame = cap.read()
            if not ret:
                continue

            results = self.model(frame, stream=True, verbose=False)

            fire_flag = False
            best_confidence = 0.0

            for result in results:
                for box in result.boxes:
                    confidence = float(box.conf[0])

                    # Bu kural mevcut GUI/FPGA yangın algılama kuralıdır.
                    if confidence >= DETECTION_CONF_THRESHOLD:
                        fire_flag = True
                        best_confidence = max(best_confidence, confidence)

                        x1, y1, x2, y2 = map(int, box.xyxy[0])

                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                        cv2.putText(
                            frame,
                            f"FIRE {int(confidence * 100)}%",
                            (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.9,
                            (0, 0, 255),
                            2
                        )

            self.fire_detected_signal.emit(fire_flag)

            # ====================================================
            # n8n özel kuralı
            # ====================================================
            # FPGA kuralını değiştirmez.
            # Sadece n8n bildirimini göndermek için kullanılır.
            # Şart:
            # 1) Yangın algılanacak
            # 2) Confidence en az %50 olacak
            # 3) Bu durum üst üste 3 frame devam edecek
            # 4) Son bildirimden sonra 40 saniye geçmiş olacak
            # ====================================================

            if fire_flag and best_confidence >= N8N_CONF_THRESHOLD:
                self.n8n_detection_count += 1
            else:
                self.n8n_detection_count = 0

            if self.n8n_detection_count > N8N_REQUIRED_DETECTIONS:
                self.n8n_detection_count = N8N_REQUIRED_DETECTIONS

            self.n8n_check_signal.emit(self.n8n_detection_count)

            current_time = time.time()
            n8n_confirmed = self.n8n_detection_count >= N8N_REQUIRED_DETECTIONS
            alarm_interval_ok = current_time - self.last_alarm_time >= ALARM_INTERVAL

            if n8n_confirmed and alarm_interval_ok:
                self.send_n8n_alarm(frame, best_confidence)
                self.last_alarm_time = current_time
                self.n8n_detection_count = 0
                self.n8n_check_signal.emit(0)

            self.change_pixmap_signal.emit(frame)

        cap.release()

    def send_n8n_alarm(self, frame, confidence):
        try:
            cv2.imwrite(IMAGE_PATH, frame)

            data = {
                "status": "FIRE_DETECTED",
                "message": "Fire detected by YOLO-based GUI system",
                "confidence": str(round(confidence, 2)),
                "location": LOCATION_URL
            }

            with open(IMAGE_PATH, "rb") as image_file:
                files = {
                    "image": (
                        "fire_detection_frame.jpg",
                        image_file,
                        "image/jpeg"
                    )
                }

                response = requests.post(
                    WEBHOOK_URL,
                    data=data,
                    files=files,
                    timeout=15
                )

            if response.ok:
                self.n8n_status_signal.emit(
                    f"Status: Email and Telegram sent | Confidence: {round(confidence, 2)}"
                )
            else:
                self.n8n_status_signal.emit(
                    f"Status: Notification failed | Code: {response.status_code}"
                )

        except requests.exceptions.RequestException as error:
            self.n8n_status_signal.emit(f"Status: Notification failed | {error}")

        except Exception as error:
            self.n8n_status_signal.emit(f"Status: Notification error | {error}")

    def stop(self):
        self._run_flag = False
        self.wait()


# ============================================================
# 5. UART THREAD
# ============================================================

class SerialThread(QThread):
    status_signal = pyqtSignal(str)
    data_signal = pyqtSignal(dict)

    def __init__(self, port, baud=BAUD_RATE):
        super().__init__()
        self.port = port
        self.baud = baud
        self.serial_port = None
        self._run_flag = True

    def run(self):
        try:
            self.serial_port = serial.Serial(self.port, self.baud, timeout=1)
            self.status_signal.emit("CONNECTED")
        except Exception:
            self.status_signal.emit("CONNECTION ERROR")
            self.serial_port = None
            return

        while self._run_flag:
            if self.serial_port and self.serial_port.is_open:
                try:
                    # Mevcut FPGA veri formatı korunur:
                    # T:25,D:0,I:1,R:1,M:110
                    line = self.serial_port.readline().decode("utf-8").strip()

                    if line:
                        parts = dict(item.split(":") for item in line.split(","))
                        self.data_signal.emit(parts)

                except:
                    pass

            self.msleep(100)

    def send_command(self, command):
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(command.encode())
            except:
                pass

    def stop(self):
        self._run_flag = False

        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()

        self.wait()


# ============================================================
# 6. MAIN GUI
# ============================================================

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("AI-Based Fire Detection and Monitoring System")
        self.setGeometry(100, 100, 1080, 740)
        self.setStyleSheet(
            f"background-color: {COLORS['background']}; color: {COLORS['text']};"
        )

        self.serial_thread = None

        self.last_fire_state = False
        self.last_fire_seen_time = 0
        self.last_pump_state = False
        self.last_uart_send_time = 0

        self.event_log_items = []

        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        main_layout = QHBoxLayout(main_widget)

        # ---------------- CAMERA PANEL ----------------

        self.video_label = QLabel("Initializing Camera...")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setStyleSheet(
            f"""
            background-color: #000000;
            border: 2px solid {COLORS['border']};
            border-radius: 6px;
            """
        )

        main_layout.addWidget(self.video_label)

        # ---------------- RIGHT PANEL ----------------

        right_panel = QVBoxLayout()

        groupbox_style = f"""
            QGroupBox {{
                border: 2px solid {COLORS['border']};
                border-radius: 8px;
                margin-top: 14px;
                padding-top: 14px;
                font-weight: bold;
                color: {COLORS['text']};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 10px;
                color: {COLORS['primary']};
            }}
        """

        # ====================================================
        # DEVICE CONNECTION
        # ====================================================

        grp_conn = QGroupBox("Device Connection")
        grp_conn.setStyleSheet(groupbox_style)

        vbox_conn = QVBoxLayout()
        hbox_port = QHBoxLayout()

        self.cmb_ports = QComboBox()
        self.cmb_ports.setStyleSheet(
            f"""
            background-color: {COLORS['card']};
            color: {COLORS['text']};
            padding: 5px;
            border-radius: 4px;
            """
        )

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setFixedWidth(70)
        self.btn_refresh.setStyleSheet(
            f"""
            background-color: {COLORS['card']};
            color: {COLORS['text']};
            padding: 5px;
            border-radius: 4px;
            """
        )
        self.btn_refresh.clicked.connect(self.scan_ports)

        hbox_port.addWidget(QLabel("Port"))
        hbox_port.addWidget(self.cmb_ports)
        hbox_port.addWidget(self.btn_refresh)

        vbox_conn.addLayout(hbox_port)

        self.btn_connect = QPushButton("Connect to Device")
        self.btn_connect.setStyleSheet(
            f"""
            background-color: {COLORS['primary']};
            color: white;
            font-weight: bold;
            padding: 10px;
            border-radius: 5px;
            """
        )
        self.btn_connect.clicked.connect(self.toggle_connection)

        vbox_conn.addWidget(self.btn_connect)

        self.lbl_conn = QLabel("Status: WAITING")
        self.lbl_conn.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.lbl_conn.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_conn.setStyleSheet(f"color: {COLORS['warning']};")

        vbox_conn.addWidget(self.lbl_conn)

        grp_conn.setLayout(vbox_conn)
        right_panel.addWidget(grp_conn)

        # ====================================================
        # SECURITY POLICY
        # ====================================================

        grp_config = QGroupBox("Security Policy")
        grp_config.setStyleSheet(groupbox_style)

        vbox_config = QVBoxLayout()

        self.lbl_policy = QLabel("WAITING FOR HARDWARE...")
        self.lbl_policy.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.lbl_policy.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_policy.setStyleSheet(
            f"""
            color: {COLORS['primary']};
            background-color: {COLORS['card_dark']};
            padding: 10px;
            border-radius: 5px;
            """
        )

        vbox_config.addWidget(self.lbl_policy)

        grp_config.setLayout(vbox_config)
        right_panel.addWidget(grp_config)

        # ====================================================
        # NOTIFICATION STATUS
        # ====================================================
        # n8n kuralı arayüzde gösterilir.
        # Bu panel AI Confidence paneli değildir.
        # Sadece bildirim gönderme şartını ve durumunu gösterir.

        grp_n8n = QGroupBox("Notification Status")
        grp_n8n.setStyleSheet(groupbox_style)

        vbox_n8n = QVBoxLayout()

        self.lbl_n8n_rule = QLabel("Rule: 3 detections + min 50% confidence")
        self.lbl_n8n_rule.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        self.lbl_n8n_rule.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_n8n_rule.setStyleSheet(
            f"""
            color: {COLORS['primary']};
            background-color: {COLORS['card_dark']};
            padding: 6px;
            border-radius: 5px;
            """
        )

        self.lbl_n8n_check = QLabel("n8n Check: 0/3")
        self.lbl_n8n_check.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        self.lbl_n8n_check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_n8n_check.setStyleSheet(
            f"""
            color: {COLORS['warning']};
            background-color: {COLORS['card_dark']};
            padding: 6px;
            border-radius: 5px;
            """
        )

        self.lbl_n8n_status = QLabel("Status: Waiting")
        self.lbl_n8n_status.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        self.lbl_n8n_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_n8n_status.setStyleSheet(
            f"""
            color: {COLORS['warning']};
            background-color: {COLORS['card_dark']};
            padding: 6px;
            border-radius: 5px;
            """
        )

        vbox_n8n.addWidget(self.lbl_n8n_rule)
        vbox_n8n.addWidget(self.lbl_n8n_check)
        vbox_n8n.addWidget(self.lbl_n8n_status)

        grp_n8n.setLayout(vbox_n8n)
        right_panel.addWidget(grp_n8n)

        # ====================================================
        # TEMPERATURE
        # ====================================================
        # Mevcut kural korunur.
        # T değeri FPGA'dan gelirse burada gösterilir.

        grp_temp = QGroupBox("Ambient Temperature")
        grp_temp.setStyleSheet(groupbox_style)

        vbox_temp = QVBoxLayout()

        self.lbl_temp = QLabel("-- °C")
        self.lbl_temp.setFont(QFont("Arial", 36, QFont.Weight.Bold))
        self.lbl_temp.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_temp.setStyleSheet(f"color: {COLORS['text']};")

        vbox_temp.addWidget(self.lbl_temp)

        grp_temp.setLayout(vbox_temp)
        right_panel.addWidget(grp_temp)

        # ====================================================
        # SENSOR STATUS
        # ====================================================

        grp_sensors = QGroupBox("Sensor & Alarm Status")
        grp_sensors.setStyleSheet(groupbox_style)

        vbox_sensors = QVBoxLayout()

        self.lbl_reason = QLabel("SYSTEM NORMAL")
        self.lbl_reason.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self.lbl_reason.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_reason.setStyleSheet(f"color: {COLORS['success']};")

        vbox_sensors.addWidget(self.lbl_reason)
        vbox_sensors.addWidget(QLabel("-" * 40))

        self.led_cam = self.create_led_row(vbox_sensors, "Camera Verification")
        self.led_smoke = self.create_led_row(vbox_sensors, "Smoke Sensor")
        self.led_heat = self.create_led_row(vbox_sensors, "Heat Sensor")

        grp_sensors.setLayout(vbox_sensors)
        right_panel.addWidget(grp_sensors)

        # ====================================================
        # PUMP STATUS
        # ====================================================

        self.lbl_relay = QLabel("PUMP: INACTIVE")
        self.lbl_relay.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        self.lbl_relay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_relay.setStyleSheet(
            f"""
            background-color: {COLORS['card']};
            color: {COLORS['text']};
            padding: 15px;
            border-radius: 8px;
            margin-top: 10px;
            border: 2px solid {COLORS['border']};
            """
        )

        right_panel.addWidget(self.lbl_relay)

        # ====================================================
        # EVENT LOG
        # ====================================================
        # Event Log kaldırılmadı.
        # Son 5 önemli olay gösterilir.
        # Fire cleared yazılmaz çünkü kamera dalgalanmalarında logu gereksiz doldurur.

        grp_log = QGroupBox("Event Log")
        grp_log.setStyleSheet(groupbox_style)

        vbox_log = QVBoxLayout()

        self.lbl_event_log = QLabel("No events yet")
        self.lbl_event_log.setFont(QFont("Arial", 9))
        self.lbl_event_log.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.lbl_event_log.setStyleSheet(
            f"""
            color: {COLORS['muted']};
            background-color: {COLORS['card_dark']};
            padding: 8px;
            border-radius: 5px;
            """
        )

        vbox_log.addWidget(self.lbl_event_log)

        grp_log.setLayout(vbox_log)
        right_panel.addWidget(grp_log)

        right_panel.addStretch()
        main_layout.addLayout(right_panel)

        self.scan_ports()

        self.video_thread = VideoThread()
        self.video_thread.change_pixmap_signal.connect(self.update_image)
        self.video_thread.fire_detected_signal.connect(self.handle_fire_detection)
        self.video_thread.n8n_status_signal.connect(self.update_n8n_status)
        self.video_thread.n8n_check_signal.connect(self.update_n8n_check)
        self.video_thread.start()

    # ========================================================
    # UI HELPERS
    # ========================================================

    def create_led_row(self, layout, text):
        row_layout = QHBoxLayout()

        lbl_text = QLabel(text)
        lbl_text.setFont(QFont("Arial", 11))
        lbl_text.setStyleSheet(f"color: {COLORS['text']};")

        led = QLabel()
        led.setFixedSize(20, 20)
        self.set_led_state(led, False)

        row_layout.addWidget(lbl_text)
        row_layout.addStretch()
        row_layout.addWidget(led)

        layout.addLayout(row_layout)

        return led

    def set_led_state(self, led_widget, is_active, active_color=None):
        if active_color is None:
            active_color = COLORS["danger"]

        if is_active:
            led_widget.setStyleSheet(
                f"""
                background-color: {active_color};
                border-radius: 10px;
                border: 2px solid {COLORS['text']};
                """
            )
        else:
            led_widget.setStyleSheet(
                f"""
                background-color: {COLORS['led_off']};
                border-radius: 10px;
                border: 1px solid {COLORS['border']};
                """
            )

    def add_event_log(self, text):
        current_time = time.strftime("%H:%M:%S")

        self.event_log_items.append(f"[{current_time}] {text}")
        self.event_log_items = self.event_log_items[-5:]

        self.lbl_event_log.setText("\n".join(self.event_log_items))

    # ========================================================
    # PORT MANAGEMENT
    # ========================================================

    def scan_ports(self):
        self.cmb_ports.clear()

        ports = serial.tools.list_ports.comports()

        for port in ports:
            self.cmb_ports.addItem(port.device)

        if self.cmb_ports.count() == 0:
            self.cmb_ports.addItem("No Device Found")

    def toggle_connection(self):
        if self.serial_thread is not None and self.serial_thread.isRunning():
            self.serial_thread.stop()
            self.serial_thread = None

            self.update_conn_status("DISCONNECTED")
            self.lbl_policy.setText("WAITING FOR HARDWARE...")

        else:
            selected_port = self.cmb_ports.currentText()

            if selected_port == "No Device Found" or not selected_port:
                return

            self.lbl_conn.setText("Status: CONNECTING...")

            self.serial_thread = SerialThread(port=selected_port)
            self.serial_thread.status_signal.connect(self.update_conn_status)
            self.serial_thread.data_signal.connect(self.update_sensor_data)
            self.serial_thread.start()

    # ========================================================
    # CAMERA UPDATE
    # ========================================================

    def update_image(self, cv_img):
        qt_img = self.convert_cv_qt(cv_img)
        self.video_label.setPixmap(qt_img)

    def convert_cv_qt(self, cv_img):
        rgb_image = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)

        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w

        convert_to_qt = QImage(
            rgb_image.data,
            w,
            h,
            bytes_per_line,
            QImage.Format.Format_RGB888
        )

        pixmap = convert_to_qt.scaled(
            640,
            480,
            Qt.AspectRatioMode.KeepAspectRatio
        )

        return QPixmap.fromImage(pixmap)

    # ========================================================
    # FIRE HANDLER
    # ========================================================

    def handle_fire_detection(self, is_fire):
        current_time = time.time()

        if is_fire:
            self.last_fire_seen_time = current_time

            self.set_led_state(self.led_cam, True, active_color=COLORS["danger"])

            self.lbl_reason.setText("FIRE DETECTED")
            self.lbl_reason.setStyleSheet(f"color: {COLORS['danger']};")

            if not self.last_fire_state:
                self.add_event_log("Fire detected")

            # Mevcut kural korunur:
            # Kamera yangın algılarsa FPGA'ya '1' gönderilir.
            if (
                self.serial_thread
                and self.serial_thread.isRunning()
                and current_time - self.last_uart_send_time >= UART_SEND_INTERVAL
            ):
                self.serial_thread.send_command("1")
                self.last_uart_send_time = current_time

                if not self.last_fire_state:
                    self.add_event_log("FPGA signal sent")

            self.last_fire_state = True

        else:
            recently_seen_fire = (
                current_time - self.last_fire_seen_time < FIRE_STATE_HOLD_TIME
            )

            if not recently_seen_fire:
                self.set_led_state(self.led_cam, False)

                self.lbl_reason.setText("SYSTEM NORMAL")
                self.lbl_reason.setStyleSheet(f"color: {COLORS['success']};")

                self.last_fire_state = False

    # ========================================================
    # n8n UI UPDATE
    # ========================================================

    def update_n8n_check(self, count):
        self.lbl_n8n_check.setText(f"n8n Check: {count}/{N8N_REQUIRED_DETECTIONS}")

        if count == 0:
            color = COLORS["warning"]
        elif count < N8N_REQUIRED_DETECTIONS:
            color = COLORS["primary"]
        else:
            color = COLORS["success"]

        self.lbl_n8n_check.setStyleSheet(
            f"""
            color: {color};
            background-color: {COLORS['card_dark']};
            padding: 6px;
            border-radius: 5px;
            """
        )

    def update_n8n_status(self, status):
        self.lbl_n8n_status.setText(status)

        if "sent" in status.lower():
            color = COLORS["success"]
            self.add_event_log("Email and Telegram sent")

        elif "failed" in status.lower() or "error" in status.lower():
            color = COLORS["danger"]
            self.add_event_log("Notification failed")

        else:
            color = COLORS["warning"]

        self.lbl_n8n_status.setStyleSheet(
            f"""
            color: {color};
            background-color: {COLORS['card_dark']};
            padding: 6px;
            border-radius: 5px;
            """
        )

    # ========================================================
    # FPGA CONNECTION STATUS
    # ========================================================

    def update_conn_status(self, status):
        self.lbl_conn.setText(f"Status: {status}")

        if status == "CONNECTED":
            self.add_event_log("FPGA connected")

            self.lbl_conn.setStyleSheet(f"color: {COLORS['success']};")

            self.btn_connect.setText("Disconnect")
            self.btn_connect.setStyleSheet(
                f"""
                background-color: {COLORS['danger_dark']};
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
                """
            )

            self.cmb_ports.setEnabled(False)
            self.btn_refresh.setEnabled(False)

        elif status == "DISCONNECTED":
            self.add_event_log("FPGA disconnected")

            self.lbl_conn.setStyleSheet(f"color: {COLORS['warning']};")

            self.btn_connect.setText("Connect to Device")
            self.btn_connect.setStyleSheet(
                f"""
                background-color: {COLORS['primary']};
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
                """
            )

            self.cmb_ports.setEnabled(True)
            self.btn_refresh.setEnabled(True)

        else:
            self.add_event_log("FPGA connection error")

            self.lbl_conn.setStyleSheet(f"color: {COLORS['danger']};")

            self.btn_connect.setText("Connect to Device")
            self.btn_connect.setStyleSheet(
                f"""
                background-color: {COLORS['primary']};
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
                """
            )

            self.cmb_ports.setEnabled(True)
            self.btn_refresh.setEnabled(True)

            if self.serial_thread:
                self.serial_thread.stop()
                self.serial_thread = None

    # ========================================================
    # FPGA DATA UPDATE
    # ========================================================

    def update_sensor_data(self, data):
        # Mevcut T kuralı korunur.
        # FPGA T gönderirse sıcaklık değeri GUI'de gösterilir.
        if "T" in data:
            self.lbl_temp.setText(f"{data['T']} °C")

        # D = Smoke sensor digital trigger.
        if "D" in data:
            self.set_led_state(
                self.led_smoke,
                data["D"] == "1",
                active_color=COLORS["danger"]
            )

        # I = Heat sensor digital trigger.
        if "I" in data:
            self.set_led_state(
                self.led_heat,
                data["I"] == "1",
                active_color=COLORS["danger"]
            )

        # R = Relay / Pump status.
        if "R" in data:
            pump_active = data["R"] == "1"

            if pump_active:
                self.lbl_relay.setText("PUMP: ACTIVE")
                self.lbl_relay.setStyleSheet(
                    f"""
                    background-color: {COLORS['danger_dark']};
                    color: white;
                    padding: 15px;
                    border-radius: 8px;
                    margin-top: 10px;
                    """
                )
            else:
                self.lbl_relay.setText("PUMP: INACTIVE")
                self.lbl_relay.setStyleSheet(
                    f"""
                    background-color: {COLORS['card']};
                    color: {COLORS['text']};
                    padding: 15px;
                    border-radius: 8px;
                    margin-top: 10px;
                    border: 2px solid {COLORS['border']};
                    """
                )

            if pump_active != self.last_pump_state:
                if pump_active:
                    self.add_event_log("Pump activated")
                else:
                    self.add_event_log("Pump deactivated")

            self.last_pump_state = pump_active

        # M = Security mode.
        if "M" in data:
            modes = {
                "000": "Any Sensor Triggers (OR)",
                "100": "Camera + (Smoke OR Heat)",
                "010": "Smoke + (Camera OR Heat)",
                "001": "Heat + (Camera OR Smoke)",
                "110": "Camera AND Smoke Required",
                "101": "Camera AND Heat Required",
                "011": "Smoke AND Heat Required",
                "111": "All Sensors Required (AND)"
            }

            policy_text = modes.get(data["M"], "Unknown Policy")
            self.lbl_policy.setText(f"Active Mode:\n{policy_text}")

    # ========================================================
    # SAFE CLOSE
    # ========================================================

    def closeEvent(self, event):
        self.video_thread.stop()

        if self.serial_thread:
            self.serial_thread.stop()

        event.accept()


# ============================================================
# 7. PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())