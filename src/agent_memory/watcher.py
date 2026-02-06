import time
import logging
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from .memory_warmup import warmup
from .config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)


class MemoryChangeHandler(FileSystemEventHandler):
    """
    Watches for changes in the agent_instructions directory
    and triggers a memory refresh.
    """
    def __init__(self):
        self.last_modified = 0
        self.cooldown = 2

    def on_modified(self, event):
        if event.is_directory:
            return

        if not event.src_path.endswith(".md"):
            return

        current_time = time.time()
        if current_time - self.last_modified < self.cooldown:
            return

        self.last_modified = current_time
        logging.info(f"Detected change in: {Path(event.src_path).name}")

        try:
            logging.info("Triggering memory refresh...")
            warmup()
            logging.info("Memory refresh complete.")
        except Exception as e:
            logging.error(f"Error during memory refresh: {e}")


if __name__ == "__main__":
    if not settings.project_root.exists():
        logging.error(f"PROJECT_ROOT {settings.project_root} does not exist. Cannot start watcher.")
        exit(1)

    event_handler = MemoryChangeHandler()
    observer = Observer()
    observer.schedule(event_handler, path=str(settings.project_root), recursive=True)

    logging.info(f"Watching for changes in: {settings.project_root}")
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()

    observer.join()
