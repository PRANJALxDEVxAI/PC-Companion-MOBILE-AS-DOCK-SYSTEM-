import os
import threading
import time
import webbrowser

import pystray
import uvicorn
from PIL import Image, ImageDraw
from pystray import MenuItem as item

from src.pc_companion.config import CONFIG_PATH, get_config
from src.pc_companion.server import app, get_local_ip

PORT = int(get_config().get("port", 8000))


def create_icon():
    image = Image.new("RGB", (64, 64), "#161b22")
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle(
        (8, 8, 56, 56),
        radius=12,
        fill="#238636"
    )

    draw.text((19, 20), "PC", fill="white")

    return image


def open_dashboard(icon, menu_item):
    for _ in range(30):
        if server.started:
            webbrowser.open(f"http://127.0.0.1:{PORT}/dock")
            return

        time.sleep(0.2)

    print("Server did not start in time.")


def show_pairing_info(icon, menu_item):
    # Shows a Windows notification with what to type into the phone app
    icon.notify(
        f"PC address: {get_local_ip()}:{PORT}\nAccess code: {get_config()['token']}",
        "PC Companion - phone pairing",
    )


def open_config(icon, menu_item):
    os.startfile(str(CONFIG_PATH))


def exit_app(icon, menu_item):
    server.should_exit = True
    icon.stop()


server = uvicorn.Server(
    uvicorn.Config(
        app,
        host="0.0.0.0",
        port=PORT,
        log_level="warning",
        log_config=None,
        access_log=False
    )
)


def main():
    server_thread = threading.Thread(
        target=server.run,
        daemon=True
    )
    server_thread.start()

    menu = pystray.Menu(
        item("Open Dashboard", open_dashboard, default=True),
        item("Phone pairing info", show_pairing_info),
        item("Open config file", open_config),
        item("Exit", exit_app)
    )

    icon = pystray.Icon(
        "PC Companion",
        create_icon(),
        "PC Companion",
        menu
    )

    icon.run()


if __name__ == "__main__":
    main()
