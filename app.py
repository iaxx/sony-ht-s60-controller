import customtkinter as ctk
import threading
import asyncio
from sony_soundbar import run as send_command

# Configure modern appearance
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class SoundbarApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Sony HT-S60 Controller")
        self.geometry("400x300")
        self.resizable(False, False)

        # Title Label
        self.title_label = ctk.CTkLabel(self, text="Sony HT-S60", font=ctk.CTkFont(size=24, weight="bold"))
        self.title_label.pack(pady=(20, 10))

        # Power Controls Frame
        self.power_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.power_frame.pack(pady=20)

        # Power On Button (Blue)
        self.btn_on = ctk.CTkButton(
            self.power_frame, text="Power On", 
            fg_color="#1f6aa5", hover_color="#144870", text_color="white",
            command=self.power_on
        )
        self.btn_on.pack(side="left", padx=10)

        # Power Off Button (Red)
        self.btn_off = ctk.CTkButton(
            self.power_frame, text="Power Off", 
            fg_color="#c0392b", hover_color="#922b21", text_color="white",
            command=self.power_off
        )
        self.btn_off.pack(side="right", padx=10)

        # Volume Label
        self.vol_label = ctk.CTkLabel(self, text="Volume: 15", font=ctk.CTkFont(size=16))
        self.vol_label.pack(pady=(20, 5))

        # Volume Slider
        # Assuming volume range 0 to 50 based on typical soundbars
        self.volume_slider = ctk.CTkSlider(
            self, from_=0, to=50, number_of_steps=50, 
            command=self.slider_event
        )
        self.volume_slider.set(15)
        self.volume_slider.pack(pady=10, padx=40, fill="x")

        # Variables for 300ms Debounce
        self.debounce_timer = None

        # MAC Address Label
        self.mac_label = ctk.CTkLabel(self, text="MAC: Not Cached", font=ctk.CTkFont(size=12, slant="italic"), text_color="gray")
        self.mac_label.pack(side="bottom", pady=10)
        self.update_mac_label()

    def update_mac_label(self):
        import os
        if os.path.exists("soundbar_mac.txt"):
            with open("soundbar_mac.txt", "r") as f:
                mac = f.read().strip()
            self.mac_label.configure(text=f"MAC: {mac}")
        self.after(2000, self.update_mac_label)

    def execute_command_bg(self, cmd_type, value):
        """Runs the BLE async command in a background thread to keep UI responsive."""
        def task():
            try:
                # We create a new event loop for the background thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(send_command(cmd_type, value))
            except Exception as e:
                print(f"Error sending command: {e}")
        
        threading.Thread(target=task, daemon=True).start()

    def power_on(self):
        print("UI: Power On Clicked")
        self.execute_command_bg("power", "on")

    def power_off(self):
        print("UI: Power Off Clicked")
        self.execute_command_bg("power", "off")

    def slider_event(self, value):
        """Called repeatedly as the slider is dragged."""
        vol = int(value)
        self.vol_label.configure(text=f"Volume: {vol}")
        
        # Cancel the previous timer if the user is still dragging
        if self.debounce_timer is not None:
            self.after_cancel(self.debounce_timer)
            
        # Set a new timer to execute send_volume 300ms after sliding STOPS
        self.debounce_timer = self.after(300, self.send_volume, vol)

    def send_volume(self, vol):
        """Executes the volume command after the 300ms debounce."""
        print(f"UI: Sending Volume {vol}")
        self.execute_command_bg("volume", str(vol))

if __name__ == "__main__":
    app = SoundbarApp()
    app.mainloop()
