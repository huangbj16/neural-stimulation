import sys
import time
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                           QHBoxLayout, QSlider, QLabel, QPushButton, 
                           QProgressBar, QComboBox, QGroupBox)
from PyQt6.QtCore import Qt, QTimer
from python_ble_api import python_ble_api
from python_ble_api import CMD_VOLTAGE, CMD_FREQUENCY, CMD_START

class BLEControllerGUI(QMainWindow):
    def __init__(self, ble_api):
        super().__init__()
        
        self.ble_api = ble_api
        self.connected_device = None
        
        self.init_ui()
        
        # Scan for devices on startup
        self.scan_devices()
        
    def init_ui(self):
        self.setWindowTitle("BLE Device Controller")
        self.setGeometry(100, 100, 500, 400)
        
        # Main widget and layout
        main_widget = QWidget()
        main_layout = QVBoxLayout()
        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)
        
        # Connection group
        connection_group = QGroupBox("Device Connection")
        connection_layout = QVBoxLayout()
        
        # Device selection dropdown and scan button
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
        
        # Connection status
        self.connection_status = QLabel("Status: Disconnected")
        
        connection_layout.addLayout(device_layout)
        connection_layout.addWidget(self.connection_status)
        connection_group.setLayout(connection_layout)
        main_layout.addWidget(connection_group)
        
        # Controls group
        controls_group = QGroupBox("Device Controls")
        controls_layout = QVBoxLayout()
        
        # Voltage control
        voltage_layout = QHBoxLayout()
        voltage_layout.addWidget(QLabel("Voltage:"))
        self.voltage_slider = QSlider(Qt.Orientation.Horizontal)
        self.voltage_slider.setRange(100, 300)  # Assuming voltage range 1-3V
        self.voltage_slider.setValue(100)  # Default value from example
        self.voltage_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.voltage_slider.setTickInterval(10)
        self.voltage_slider.valueChanged.connect(self.update_voltage_display)
        self.voltage_slider.sliderReleased.connect(self.send_voltage_command)
        
        self.voltage_value = QLabel("1V")
        voltage_layout.addWidget(self.voltage_slider)
        voltage_layout.addWidget(self.voltage_value)
        controls_layout.addLayout(voltage_layout)
        
        # Frequency control
        freq_layout = QHBoxLayout()
        freq_layout.addWidget(QLabel("Frequency:"))
        self.freq_slider = QSlider(Qt.Orientation.Horizontal)
        self.freq_slider.setRange(1, 2000)  # Assuming frequency range 1-2000Hz
        self.freq_slider.setValue(100)  # Default value from example
        self.freq_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.freq_slider.setTickInterval(100)
        self.freq_slider.valueChanged.connect(self.update_frequency_display)
        self.freq_slider.sliderReleased.connect(self.send_frequency_command)
        
        self.freq_value = QLabel("100Hz")
        freq_layout.addWidget(self.freq_slider)
        freq_layout.addWidget(self.freq_value)
        controls_layout.addLayout(freq_layout)
        
        # Start button
        self.start_button = QPushButton("Start")
        self.start_button.setEnabled(False)  # Disabled until connected
        self.start_button.clicked.connect(self.start_device)
        controls_layout.addWidget(self.start_button)
        
        # Status message
        self.status_message = QLabel("Ready")
        controls_layout.addWidget(self.status_message)
        
        controls_group.setLayout(controls_layout)
        main_layout.addWidget(controls_group)
        
        # Set initial state - controls disabled until connected
        self.update_controls_state(False)
        
    def scan_devices(self):
        """Scan for BLE devices and update the combo box"""
        self.status_message.setText("Scanning for devices...")
        self.scan_button.setEnabled(False)
        
        # Get device names from the BLE API
        try:
            device_names = self.ble_api.get_ble_devices()
            
            # Clear and update combo box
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
        """Connect to or disconnect from the selected device"""
        if self.connected_device:
            # Disconnect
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
            # Connect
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
                    self.send_voltage_command()  # Send initial voltage command
                    time.sleep(0.2)
                    self.send_frequency_command()  # Send initial frequency command
                else:
                    self.status_message.setText(f"Failed to connect to {selected_device}")
            except Exception as e:
                self.status_message.setText(f"Error connecting: {str(e)}")
    
    def update_controls_state(self, enabled):
        """Enable or disable control elements based on connection state"""
        self.voltage_slider.setEnabled(enabled)
        self.freq_slider.setEnabled(enabled)
        self.start_button.setEnabled(enabled)

    def update_voltage_display(self, value):
        """Update voltage display without sending command"""
        volt_value = value/100
        self.voltage_value.setText(f"{volt_value}V")
    
    def send_voltage_command(self):
        """Send voltage command only when slider is released"""
        value = self.voltage_slider.value()/100
        
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_VOLTAGE, value)
                self.status_message.setText(f"Voltage set to {value}V")
            except Exception as e:
                self.status_message.setText(f"Error setting voltage: {str(e)}")
    
    def update_frequency_display(self, value):
        """Update frequency display without sending command"""
        self.freq_value.setText(f"{value}Hz")
    
    def send_frequency_command(self):
        """Send frequency command only when slider is released"""
        value = self.freq_slider.value()
        
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_FREQUENCY, value)
                self.status_message.setText(f"Frequency set to {value}Hz")
            except Exception as e:
                self.status_message.setText(f"Error setting frequency: {str(e)}")

    def start_device(self):
        """Send start command to the device"""
        if self.connected_device:
            try:
                self.ble_api.send_command(CMD_START)
                self.status_message.setText("Device started")
                
                # Temporarily disable the start button to prevent multiple clicks
                self.start_button.setEnabled(False)
                QTimer.singleShot(1000, lambda: self.start_button.setEnabled(True))
            except Exception as e:
                self.status_message.setText(f"Error starting device: {str(e)}")


if __name__ == '__main__':
    # Example usage
    app = QApplication(sys.argv)
    
    # Initialize BLE API (from your code)
    ble_api = python_ble_api()
    
    # Create and show GUI
    window = BLEControllerGUI(ble_api)
    window.show()
    
    sys.exit(app.exec())