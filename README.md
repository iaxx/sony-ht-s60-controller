# Sony HT-S60 Controller

If you have an HT-S60 Home Theatre system and you can't be bothered to use the 'Bravia Connect' app that asks you to agree to 3 different privacy policies before it even lets you use your speakers this is for you. 

This proved to be more annoying than I initially thought. The HT system doesn't use simple hex commands, it wraps Google Protobuf data inside a custom frame with a calculated checksum. Then it silently drops all commands if the app doesn't acknowledge its events by toggling a sequence bit. It also requires all data to be chunked into exactly 20 bytes at the application layer. 

![Sony HT‑S60 UI preview](preview.png)

## Features
- **Power On / Power Off** 
- **Volume Slider** 
- **MAC address caching** – the application stores the soundbar’s MAC address in `soundbar_mac.txt` to speed up subsequent connections.
- **Automatic fallback** – if the cached address cannot be found, the app scans for the soundbar and updates the cache. - For some reason the HT-S60 cycles through several MAC Addresses every now and then. 

## Installation (from source)
```bash
# Clone the repository (once we push it to GitHub)
git clone https://github.com/iaxx/Sony-HT-S60-Controller.git
cd Sony-HT-S60-Controller

# Create a virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate   # on Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Running the application
```bash
python app.py
```
The UI will launch. The cached MAC address (if any) is shown at the bottom of the window.

## How?

- The soundbar exposes two BLE characteristics (UUID `5b833c66‑6bc7‑4802‑8e9a‑723ceca4bd8f` for TX and `5b833c67‑6bc7‑4802‑8e9a‑723ceca4bd8f` for RX). All commands travel over these.

- Each command is wrapped in a start byte 0x3E, a 10‑byte header (0x07 + sequence byte + length fields), the Google‑Protobuf payload, a checksum byte, and an end byte 0x3C.

- The payloads themselves are protobuf messages that encode features such as power (Aa), absolute volume (Va). By decoding the captured packets we extracted the exact protobuf fields and their binary values.

- The soundbar expects a two‑step handshake (handshake 1 and 2) before accepting any functional command. After every notification it sends, the app must reply with an ACK that flips the sequence bit (0x01 seq). If the ACK is missing, the soundbar drops all subsequent commands.

- The device only accepts 20‑byte GATT writes. Larger packets must be split into 20‑byte chunks; otherwise the command is ignored.


## License
MIT – you are free to use, modify, and distribute this software.


