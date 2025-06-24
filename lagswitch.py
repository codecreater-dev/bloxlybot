import subprocess
import keyboard
import threading
import time
import sys

ADAPTER_NAME = "Ethernet"  # Change this to your adapter name

class NetworkLagSwitch:
    def __init__(self):
        self.is_disabled = False       # Is adapter currently disabled?
        self.script_enabled = True     # Is script active (listening keys)?
        self.lock = threading.Lock()

        self.stopwatch_running = False
        self.stopwatch_start_time = None
        self.stopwatch_thread = None

        # Register hotkeys
        keyboard.on_press_key('g', self.on_g_press)
        keyboard.on_press_key(']', self.on_toggle_script)
        keyboard.on_press_key('p', self.on_stop_stopwatch)

        print(f"Press 'G' to toggle network adapter '{ADAPTER_NAME}' ON/OFF.")
        print("Press ']' to disable/enable this script.")
        print("Press 'P' to stop the stopwatch.")

        keyboard.wait()  # Keeps the script running

    def disable_adapter(self):
        print("Disabling adapter...")
        subprocess.run(['netsh', 'interface', 'set', 'interface', ADAPTER_NAME, 'disable'], shell=True)
        self.is_disabled = True
        self.start_stopwatch()

    def enable_adapter(self):
        print("Enabling adapter...")
        subprocess.run(['netsh', 'interface', 'set', 'interface', ADAPTER_NAME, 'enable'], shell=True)
        self.is_disabled = False
        # Optionally stop stopwatch here if needed

    def toggle_adapter(self):
        with self.lock:
            if self.is_disabled:
                self.enable_adapter()
            else:
                self.disable_adapter()

    def on_g_press(self, event):
        if self.script_enabled:
            self.toggle_adapter()

    def on_toggle_script(self, event):
        with self.lock:
            self.script_enabled = not self.script_enabled
            state = "enabled" if self.script_enabled else "disabled"
            print(f"Script {state}.")

    def start_stopwatch(self):
        if self.stopwatch_running:
            return  # Already running
        self.stopwatch_running = True
        self.stopwatch_start_time = time.time()
        self.stopwatch_thread = threading.Thread(target=self.stopwatch_loop, daemon=True)
        self.stopwatch_thread.start()

    def stopwatch_loop(self):
        while self.stopwatch_running:
            elapsed = time.time() - self.stopwatch_start_time
            sys.stdout.write(f"\rStopwatch: {elapsed:.2f} seconds")
            sys.stdout.flush()
            time.sleep(0.1)
        print()  # newline after stopping

    def on_stop_stopwatch(self, event):
        with self.lock:
            if self.stopwatch_running:
                self.stopwatch_running = False
                elapsed = time.time() - self.stopwatch_start_time
                print(f"\nStopwatch stopped at {elapsed:.2f} seconds.")
            else:
                print("Stopwatch is not running.")

if __name__ == "__main__":
    NetworkLagSwitch()
