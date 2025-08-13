import sys
import time
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSlider,
    QLabel, QPushButton, QComboBox, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer
from python_ble_api import python_ble_api
from python_ble_api import CMD_VOLTAGE, CMD_FREQUENCY1, CMD_FREQUENCY2, CMD_START

class BLEControllerGUI(QMainWindow):
    def __init__(self, ble_api):
        super().__init__()
        self.ble_api = ble_api
        self.connected_device = None
        self.init_ui()
        self.scan_devices()

    def init_ui(self):
        self.setWindowTitle("BLE Device Controller")
        self.setGeometry(100, 100, 500, 500)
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

        # Voltage Control
        voltage_layout = QHBoxLayout()
        voltage_layout.addWidget(QLabel("Voltage:"))
        self.voltage_slider = QSlider(Qt.Orientation.Horizontal)
        self.voltage_slider.setRange(0, 300)  # 1.00 to 3.00V
        self.voltage_slider.setValue(100)
        self.voltage_slider.setTickInterval(10)
        self.voltage_slider.valueChanged.connect(self.update_voltage_display)
        self.voltage_slider.sliderReleased.connect(self.send_voltage_command)
        self.voltage_value = QLabel("1.00V")
        voltage_layout.addWidget(self.voltage_slider)
        voltage_layout.addWidget(self.voltage_value)
        controls_layout.addLayout(voltage_layout)

        # Frequency 1 (GPIO12)
        freq1_layout = QHBoxLayout()
        freq1_layout.addWidget(QLabel("Frequency 1 (GPIO12):"))
        self.freq1_slider = QSlider(Qt.Orientation.Horizontal)
        self.freq1_slider.setRange(1, 2500)
        self.freq1_slider.setValue(100)
        self.freq1_slider.setTickInterval(100)
        self.freq1_slider.valueChanged.connect(self.update_frequency1_display)
        self.freq1_slider.sliderReleased.connect(self.send_frequency1_command)
        self.freq1_value = QLabel("100Hz")
        freq1_layout.addWidget(self.freq1_slider)
        freq1_layout.addWidget(self.freq1_value)
        controls_layout.addLayout(freq1_layout)

        # Frequency 2 (GPIO27)
        freq2_layout = QHBoxLayout()
        freq2_layout.addWidget(QLabel("Frequency 2 (GPIO27):"))
        self.freq2_slider = QSlider(Qt.Orientation.Horizontal)
        self.freq2_slider.setRange(1, 2500)
        self.freq2_slider.setValue(100)
        self.freq2_slider.setTickInterval(100)
        self.freq2_slider.valueChanged.connect(self.update_frequency2_display)
        self.freq2_slider.sliderReleased.connect(self.send_frequency2_command)
        self.freq2_value = QLabel("100Hz")
        freq2_layout.addWidget(self.freq2_slider)
        freq2_layout.addWidget(self.freq2_value)
        controls_layout.addLayout(freq2_layout)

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
                    self.send_voltage_command()
                    time.sleep(0.1)
                    self.send_frequency1_command()
                    time.sleep(0.1)
                    self.send_frequency2_command()
                else:
                    self.status_message.setText(f"Failed to connect to {selected_device}")
            except Exception as e:
                self.status_message.setText(f"Error connecting: {str(e)}")

    def update_controls_state(self, enabled):
        self.voltage_slider.setEnabled(enabled)
        self.freq1_slider.setEnabled(enabled)
        self.freq2_slider.setEnabled(enabled)
        self.start_button.setEnabled(enabled)

    def update_voltage_display(self, value):
        v = value / 100
        self.voltage_value.setText(f"{v:.2f}V")

    def send_voltage_command(self):
        v = self.voltage_slider.value() / 100
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_VOLTAGE, round(v, 2))
                self.status_message.setText(f"Voltage set to {v:.2f}V")
            except Exception as e:
                self.status_message.setText(f"Error setting voltage: {str(e)}")

    def update_frequency1_display(self, value):
        self.freq1_value.setText(f"{value}Hz")

    def update_frequency2_display(self, value):
        self.freq2_value.setText(f"{value}Hz")

    def send_frequency1_command(self):
        value = self.freq1_slider.value()
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_FREQUENCY1, value)
                self.status_message.setText(f"Frequency 1 set to {value}Hz")
            except Exception as e:
                self.status_message.setText(f"Error setting frequency1: {str(e)}")

    def send_frequency2_command(self):
        value = self.freq2_slider.value()
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_FREQUENCY2, value)
                self.status_message.setText(f"Frequency 2 set to {value}Hz")
            except Exception as e:
                self.status_message.setText(f"Error setting frequency2: {str(e)}")

    def start_device(self):
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_START)
                self.status_message.setText("Device started")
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
