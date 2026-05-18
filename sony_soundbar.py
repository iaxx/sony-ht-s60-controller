import asyncio
import argparse
import os
from bleak import BleakScanner, BleakClient

def build_frame(protobuf_payload, seq=0):
    header = bytes([0x07, seq, 0x00, 0x00, 0x00, 0x10, 0x00, 0x00, 0x02, 0x02])
    data = header + protobuf_payload
    checksum = sum(data) & 0xFF
    return bytes([0x3e]) + data + bytes([checksum, 0x3c])

def generate_ack(received_frame):
    if len(received_frame) < 3: return None
    # If it's a message requiring an ACK (Type 0x27 or 0x07)
    if received_frame[1] in [0x27, 0x07]:
        seq = received_frame[2]
        ack_seq = (seq + 1) % 2
        ack_frame = bytes([0x3e, 0x01, ack_seq, 0x00, 0x00, 0x00, 0x00])
        checksum = sum(ack_frame[1:]) & 0xFF
        ack_frame += bytes([checksum, 0x3c])
        return ack_frame
    return None

async def run(cmd_type, value):
    target_mac = None
    mac_file = "soundbar_mac.txt"
    
    if os.path.exists(mac_file):
        with open(mac_file, "r") as f:
            target_mac = f.read().strip()
        print(f"Using saved MAC address: {target_mac}")
    
    # Try to find the device quickly by MAC
    device = None
    if target_mac:
        device = await BleakScanner.find_device_by_address(target_mac, timeout=3.0)
        
    if not device:
        print("Device not found in cache or not advertising. Scanning for soundbar...")
        devices = await BleakScanner.discover()
        for d in devices:
            if d.name and ("BRAVIA" in d.name or "Theat" in d.name or "LE_Home" in d.name):
                target_mac = d.address
                print(f"Found: {d.name} at {target_mac}")
                with open(mac_file, "w") as f:
                    f.write(target_mac)
                break
            
    if not target_mac:
        print("Could not find the soundbar. Is it turned on and in range?")
        return

    print(f"\nConnecting to {target_mac}...")
    try:
        async with BleakClient(target_mac) as client:
            print("Connected!")
            
            TX_UUID = "5b833c66-6bc7-4802-8e9a-723ceca4bd8f"
            RX_UUID = "5b833c67-6bc7-4802-8e9a-723ceca4bd8f"
            
            tx_char = None
            for service in client.services:
                for char in service.characteristics:
                    if char.uuid.lower() == TX_UUID:
                        tx_char = char
            
            if not tx_char:
                print("Could not find TX characteristic!")
                return
                
            async def rx_callback(sender, data):
                print(f"[RX] Received: {data.hex()}")
                ack = generate_ack(data)
                if ack:
                    print(f"     Auto-ACKing with: {ack.hex()}")
                    # Send ACK in chunks of 20
                    for i in range(0, len(ack), 20):
                        await client.write_gatt_char(tx_char, ack[i:i+20], response=False)
                
            print("Enabling notifications...")
            await client.start_notify(RX_UUID, rx_callback)
            await asyncio.sleep(0.5)

            print("Sending Handshake 1...")
            init1 = bytes.fromhex("3e070000000004000010001b3c")
            for i in range(0, len(init1), 20):
                await client.write_gatt_char(tx_char, init1[i:i+20], response=False)
            await asyncio.sleep(1.0)
            
            print("Sending Handshake 2...")
            init2 = bytes.fromhex("3e070100000004000010203d2c3c")
            for i in range(0, len(init2), 20):
                await client.write_gatt_char(tx_char, init2[i:i+20], response=False)
            await asyncio.sleep(1.0)
            
            if cmd_type == "power":
                val = 1 if value.lower() == "on" else 0
                payload = bytes.fromhex(f"0a0a0a02416110012a0208{val:02x}")
                print(f"Sending Power {'ON' if val else 'OFF'}...")
            elif cmd_type == "volume":
                vol = int(value)
                payload = bytes.fromhex(f"0a0a0a0256611001220208{vol:02x}")
                print(f"Sending Volume {vol}...")
            else:
                return
                
            # Use Sequence 2 for the command, chunked to 20 bytes
            frame = build_frame(payload, seq=2)
            print(f"Raw frame: {frame.hex()}")
            for i in range(0, len(frame), 20):
                await client.write_gatt_char(tx_char, frame[i:i+20], response=False)
            
            print("Command sent! Waiting for response...")
            await asyncio.sleep(1.5)
            
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Control Sony Soundbar")
    parser.add_argument("command", choices=["power", "volume"])
    parser.add_argument("value")
    args = parser.parse_args()
    asyncio.run(run(args.command, args.value))
