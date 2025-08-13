import asyncio
import argparse
from bleak import BleakScanner, BleakClient

CHARACTERISTIC_UUID = 'f22535de-5375-44bd-8ca9-d0ea9ff9e410'
CONTROL_UNIT_NAME = 'ESP32-S3 Pulse Generator'

def level_to_bytearray(level, freq):
    """
    Convert an integer level and an integer frequency to a bytearray for BLE transmission.
    
    Args:
        level (int): The level value (0-255) to be transmitted
        freq (int): The frequency value (0-255) to be transmitted
        
        
    Returns:
        bytearray: A bytearray containing the level value
    """
    # Ensure level is within the valid uint8_t range (0-255)
    if not isinstance(level, int):
        raise TypeError("Level must be an integer")
    
    if level <= 0 or level > 100:
        raise ValueError("Level must be between 1 and 100 (uint8_t range)")
    
    # Ensure freq is within the valid uint8_t range (0-255)
    if not isinstance(freq, int):
        raise TypeError("Frequency must be an integer")
    
    if freq <= 0 or freq > 100:
        raise ValueError("Frequency must be between 1 and 100 (uint8_t range)")
        
    # Create a bytearray with a single byte containing the level value
    return bytearray([level, freq])

async def setMotor(client):
    while True:
        level = int(input('what is the level you want to trigger (1-100)?'))
        freq = int(input('what is the frequency you want to trigger (1-100)?'))
        command = level_to_bytearray(level, freq)
        await client.write_gatt_char(CHARACTERISTIC_UUID, command)

async def main():
    devices = await BleakScanner.discover()
    for d in devices:
        print('device name = ', d.name)
        if d.name != None:
            if d.name == CONTROL_UNIT_NAME:
                print('central unit BLE found!!!')
                async with BleakClient(d.address) as client:
                    print(f'BLE connected to {d.address}')
                    val = await client.read_gatt_char(CHARACTERISTIC_UUID)
                    print('current value = ', val)
                    await setMotor(client)

if __name__ == "__main__":
    # Initialize the argument parser
    parser = argparse.ArgumentParser(description="Read CHARACTERISTIC_UUID and CONTROL_UNIT_NAME from the command line.")

    # Add arguments with flags
    parser.add_argument(
        "-uuid", "--characteristic_uuid", required=False, type=str,
        default="f22535de-5375-44bd-8ca9-d0ea9ff9e410",
        help="The UUID of the characteristic"
    )
    parser.add_argument(
        "-name", "--control_unit_name", required=False, type=str, 
        default="ESP32-S3 Pulse Generator",
        help="The Bluetooth name of the control unit"
    )

    # Parse the arguments
    args = parser.parse_args()

    # Access and print the parameters
    print(f"CHARACTERISTIC_UUID: {args.characteristic_uuid}")
    print(f"CONTROL_UNIT_NAME: {args.control_unit_name}")

    CHARACTERISTIC_UUID = args.characteristic_uuid
    CONTROL_UNIT_NAME = args.control_unit_name
    
    asyncio.run(main())