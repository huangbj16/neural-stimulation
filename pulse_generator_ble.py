import sys
import time
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSlider,
    QLabel, QPushButton, QComboBox, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer
from python_ble_api import python_ble_api
from python_ble_api import CMD_VOLTAGE, CMD_PULSE, CMD_REPEAT, CMD_START


class BLEControllerGUI(QMainWindow):
    def __init__(self, ble_api):
        super().__init__()
        self.ble_api = ble_api
        self.connected_device = None
        self.init_ui()
        self.scan_devices()

    def init_ui(self):
        self.setWindowTitle("BLE Device Controller")
        self.setGeometry(100, 100, 500, 450)
        main_widget = QWidget()
        main_layout = QVBoxLayout()
        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)

        # Connection Group
        connection_group = QGroupBox("Device Connection")
        connection_layout = QVBoxLayout()
        device_layout = QHBoxLayout()
        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(250)
        self.scan_button = QPushButton("Scan")
        self.scan_button.clicked.connect(self.scan_devices)
        self.connect_button = QPushButton("Connect")
        self.connect_button.clicked.connect(self.toggle_connection)
        device_layout.addWidget(QLabel("Device:"))
        device_layout.addWidget(self.device_combo)
        device_layout.addWidget(self.scan_button)
        device_layout.addWidget(self.connect_button)
        self.connection_status = QLabel("Status: Disconnected")
        connection_layout.addLayout(device_layout)
        connection_layout.addWidget(self.connection_status)
        connection_group.setLayout(connection_layout)
        main_layout.addWidget(connection_group)

        # Controls Group
        controls_group = QGroupBox("Device Controls")
        controls_layout = QVBoxLayout()

        # Voltage Control (0.00–3.00 V)
        voltage_layout = QHBoxLayout()
        voltage_layout.addWidget(QLabel("Voltage:"))
        self.voltage_slider = QSlider(Qt.Orientation.Horizontal)
        self.voltage_slider.setRange(0, 300)  # 0.00 to 3.00V
        self.voltage_slider.setValue(100)
        self.voltage_slider.setTickInterval(10)
        self.voltage_slider.valueChanged.connect(self.update_voltage_display)
        self.voltage_slider.sliderReleased.connect(self.send_voltage_command)
        self.voltage_value = QLabel("1.00V")
        voltage_layout.addWidget(self.voltage_slider)
        voltage_layout.addWidget(self.voltage_value)
        controls_layout.addLayout(voltage_layout)

        # Pulse Width Control (10–1000 us)
        pulse_layout = QHBoxLayout()
        pulse_layout.addWidget(QLabel("Pulse width (µs):"))
        self.pulse_slider = QSlider(Qt.Orientation.Horizontal)
        self.pulse_slider.setRange(10, 1000)
        self.pulse_slider.setValue(400)
        self.pulse_slider.setTickInterval(10)
        self.pulse_slider.valueChanged.connect(self.update_pulse_display)
        self.pulse_slider.sliderReleased.connect(self.send_pulse_command)
        self.pulse_value = QLabel("400 µs")
        pulse_layout.addWidget(self.pulse_slider)
        pulse_layout.addWidget(self.pulse_value)
        controls_layout.addLayout(pulse_layout)

        # Repeat Count (Pulses per Second, 1–100)
        repeat_layout = QHBoxLayout()
        repeat_layout.addWidget(QLabel("Repeats per second:"))
        self.repeat_slider = QSlider(Qt.Orientation.Horizontal)
        self.repeat_slider.setRange(1, 100)
        self.repeat_slider.setValue(1)
        self.repeat_slider.setTickInterval(5)
        self.repeat_slider.valueChanged.connect(self.update_repeat_display)
        self.repeat_slider.sliderReleased.connect(self.send_repeat_command)
        self.repeat_value = QLabel("1 /s")
        repeat_layout.addWidget(self.repeat_slider)
        repeat_layout.addWidget(self.repeat_value)
        controls_layout.addLayout(repeat_layout)

        # Start Button
        self.start_button = QPushButton("Start")
        self.start_button.setEnabled(False)
        self.start_button.clicked.connect(self.start_device)
        controls_layout.addWidget(self.start_button)

        # Status
        self.status_message = QLabel("Ready")
        controls_layout.addWidget(self.status_message)

        controls_group.setLayout(controls_layout)
        main_layout.addWidget(controls_group)

        self.update_controls_state(False)

    def scan_devices(self):
        self.status_message.setText("Scanning for devices...")
        self.scan_button.setEnabled(False)
        try:
            device_names = self.ble_api.get_ble_devices()
            self.device_combo.clear()
            if device_names:
                self.device_combo.addItems(device_names)
                self.status_message.setText(f"Found {len(device_names)} devices")
            else:
                self.status_message.setText("No devices found")
        except Exception as e:
            self.status_message.setText(f"Error scanning: {str(e)}")
        self.scan_button.setEnabled(True)

    def toggle_connection(self):
        if self.connected_device:
            try:
                self.ble_api.disconnect_ble_device()
                self.connected_device = None
                self.connection_status.setText("Status: Disconnected")
                self.connect_button.setText("Connect")
                self.update_controls_state(False)
                self.status_message.setText("Disconnected")
            except Exception as e:
                self.status_message.setText(f"Error disconnecting: {str(e)}")
        else:
            selected_device = self.device_combo.currentText()
            if not selected_device:
                self.status_message.setText("No device selected")
                return
            try:
                success = self.ble_api.connect_ble_device(selected_device)
                if success:
                    self.connected_device = selected_device
                    self.connection_status.setText(f"Status: Connected to {selected_device}")
                    self.connect_button.setText("Disconnect")
                    self.update_controls_state(True)
                    self.status_message.setText("Connected")
                    # Push current UI state to device
                    self.send_voltage_command()
                    time.sleep(0.1)
                    self.send_pulse_command()
                    time.sleep(0.1)
                    self.send_repeat_command()
                else:
                    self.status_message.setText(f"Failed to connect to {selected_device}")
            except Exception as e:
                self.status_message.setText(f"Error connecting: {str(e)}")

    def update_controls_state(self, enabled):
        self.voltage_slider.setEnabled(enabled)
        self.pulse_slider.setEnabled(enabled)
        self.repeat_slider.setEnabled(enabled)
        self.start_button.setEnabled(enabled)

    # ----- Voltage -----
    def update_voltage_display(self, value):
        v = value / 100
        self.voltage_value.setText(f"{v:.2f}V")

    def send_voltage_command(self):
        v = self.voltage_slider.value() / 100
        if self.connected_device:
            try:
                # API expected to format "volt <value>"
                self.ble_api.send_command(CMD_VOLTAGE, round(v, 2))
                self.status_message.setText(f"Voltage set to {v:.2f}V")
            except Exception as e:
                self.status_message.setText(f"Error setting voltage: {str(e)}")

    # ----- Pulse width -----
    def update_pulse_display(self, value):
        self.pulse_value.setText(f"{value} µs")

    def send_pulse_command(self):
        width_us = int(self.pulse_slider.value())
        if self.connected_device:
            try:
                # API expected to format "pulse <microseconds>"
                self.ble_api.send_command(CMD_PULSE, width_us)
                self.status_message.setText(f"Pulse width set to {width_us} µs")
            except Exception as e:
                self.status_message.setText(f"Error setting pulse width: {str(e)}")

    # ----- Repeats per second -----
    def update_repeat_display(self, value):
        self.repeat_value.setText(f"{value} /s")

    def send_repeat_command(self):
        repeats = int(self.repeat_slider.value())
        if self.connected_device:
            try:
                # API expected to format "repeat <count_per_second>"
                self.ble_api.send_command(CMD_REPEAT, repeats)
                self.status_message.setText(f"Repeats set to {repeats} /s")
            except Exception as e:
                self.status_message.setText(f"Error setting repeats: {str(e)}")

    # ----- Start -----
    def start_device(self):
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_START)
                self.status_message.setText("Device started (1s run)")
                self.start_button.setEnabled(False)
                QTimer.singleShot(1000, lambda: self.start_button.setEnabled(True))
            except Exception as e:
                self.status_message.setText(f"Error starting device: {str(e)}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ble_api = python_ble_api()
    window = BLEControllerGUI(ble_api)
    window.show()
    sys.exit(app.exec())
