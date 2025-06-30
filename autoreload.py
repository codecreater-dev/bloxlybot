import time
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class RestartOnChange(FileSystemEventHandler):
    def __init__(self, command):
        self.command = command
        self.process = subprocess.Popen(self.command, shell=True)

    def restart(self):
        print("🔄 Restarting bot...")
        self.process.kill()
        self.process = subprocess.Popen(self.command, shell=True)

    def on_modified(self, event):
        if event.src_path.endswith(".py"):
            self.restart()

if __name__ == "__main__":
    path = "."  # current directory
    event_handler = RestartOnChange("python bot.py")  # change bot.py to your file name
    observer = Observer()
    observer.schedule(event_handler, path=path, recursive=False)
    observer.start()

    print("👀 Watching for changes... Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        event_handler.process.kill()
    observer.join()
