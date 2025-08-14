import asyncio
from bleak import BleakScanner, BleakClient
import threading
import time

CMD_VOLTAGE = "volt"
CMD_FREQUENCY1 = "freq1"
CMD_FREQUENCY2 = "freq2"
CMD_START = "start"
CMD_PULSE = "pulse"
CMD_REPEAT = "freq"

class python_ble_api:

    def __init__(self):
        self.MOTOR_UUID = 'f22535de-5375-44bd-8ca9-d0ea9ff9e410'
        self.client = None
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.run_loop, daemon=True)
        self.thread.start()

    def run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    async def send_command_async(self, command_type, command_value) -> bool:
        if command_value is None:
            command = command_type.encode('utf-8')
        else:
            command = f"{command_type} {command_value}".encode('utf-8')
        try:
            await self.client.write_gatt_char(self.MOTOR_UUID, command)
            print(f'BLE sent command to {self.MOTOR_UUID}: {command}')
            return True
        except Exception as e:
            print(f'BLE failed to send command to {self.MOTOR_UUID}. Error: {e}')
            return False

    async def get_ble_devices_async(self):
        devices = await BleakScanner.discover()
        return [d.name for d in devices if d.name != '']

    async def connect_ble_device_async(self, device_name) -> bool:
        devices = await BleakScanner.discover()
        for d in devices:
            if d.name == device_name:
                self.client = BleakClient(d.address)
                try:
                    await self.client.connect()
                    if self.client.is_connected:
                        print(f'BLE connected to {d.address}')
                        return True
                except Exception as e:
                    print(f'BLE failed to connect to {d.address}. Error: {e}')
                    return False
        print(f'BLE failed to find device with name: {device_name}')
        return False

    async def disconnect_ble_device_async(self) -> bool:
        try:
            await self.client.disconnect()
            if not self.client.is_connected:
                self.client = None
                print(f'BLE disconnected')
                return True
        except Exception as e:
            print(f'BLE failed to disconnect. Error: {e}')
        return False

    def run_async(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop)
    
    def get_ble_devices(self):
        return self.run_async(self.get_ble_devices_async()).result()

    def connect_ble_device(self, device_name):
        return self.run_async(self.connect_ble_device_async(device_name)).result()

    def disconnect_ble_device(self):
        return self.run_async(self.disconnect_ble_device_async()).result()

    def send_command(self, command_type, command_value=None):
        return self.run_async(self.send_command_async(command_type, command_value)).result()

CONTROL_UNIT_NAME = 'ESP32-S3 Pulse Generator'        

if __name__ == '__main__':
    ble_api = python_ble_api()
    print("Searching for BLE devices...")
    device_names = ble_api.get_ble_devices()
    print(device_names)
    
    # Example usage with GUI interaction:
    if CONTROL_UNIT_NAME in device_names:
        if ble_api.connect_ble_device(CONTROL_UNIT_NAME):
            ble_api.send_command(CMD_VOLTAGE, 2)
            time.sleep(2)

            ble_api.send_command(CMD_FREQUENCY, 200)
            time.sleep(2)
            
            ble_api.send_command(CMD_START)
            time.sleep(2)
            
            ble_api.disconnect_ble_device()
            time.sleep(2)
    else:
        print(f"Device {CONTROL_UNIT_NAME} not found.")

