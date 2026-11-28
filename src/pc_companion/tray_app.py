import threading
import uvicorn
import pystray
from PIL import Image, ImageDraw
from pystray import MenuItem as item
import time
import threading
import uvicorn

from src.pc_companion.server import app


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
    import webbrowser

    for _ in range(30):
        if server.started:
            webbrowser.open("http://127.0.0.1:8000/dashboard")
            return

        time.sleep(0.2)

    print("Server did not start in time.")



def exit_app(icon, menu_item):
    server.should_exit = True
    icon.stop()



server = uvicorn.Server(
    uvicorn.Config(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="warning",
        log_config=None,
        access_log=False
    )
)

server_thread = threading.Thread(
    target=server.run,
    daemon=True
)

server_thread.start()




menu = pystray.Menu(
    item("Open Dashboard", open_dashboard),
    item("Exit", exit_app)
)

icon = pystray.Icon(
    "PC Companion",
    create_icon(),
    "PC Companion",
    menu
)

icon.run()
