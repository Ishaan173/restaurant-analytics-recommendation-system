"""Start one local dashboard or open the one that is already running."""
import http.client
import json
import os
import socket
import time
import webbrowser

HOST = "127.0.0.1"
PORT = 8000


def is_restaurant(port):
    connection = http.client.HTTPConnection(HOST, port, timeout=1)
    try:
        connection.request("GET", "/openapi.json")
        response = connection.getresponse()
        if response.status != 200:
            return False
        schema = json.loads(response.read(250000))
        return schema["info"]["title"] == "Restaurant Lab | Synthetic sales"
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError):
        return False
    finally:
        connection.close()


def show(port):
    address = f"http://{HOST}:{port}/"
    print("Dashboard:", address, flush=True)
    if not os.environ.get("RESTAURANT_NO_BROWSER"):
        webbrowser.open(address)


def main(port=PORT):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            # Reserve the address before running analytics or writing reports.
            listener.bind((HOST, port))
        except OSError as error:
            print("Checking for an existing dashboard...", flush=True)
            for _ in range(12):
                if is_restaurant(port):
                    print("Restaurant Lab is already running. Opening it now.")
                    show(port)
                    return 0
                time.sleep(0.4)
            print(f"Cannot use port {port}. No running Restaurant Lab was detected.")
            print(error)
            print("See START-HERE.html for the alternative port instructions.")
            return 1

        import uvicorn

        class DashboardServer(uvicorn.Server):
            async def startup(self, sockets=None):
                await super().startup(sockets=sockets)
                if self.started:
                    print("Keep this window open. Press Ctrl+C here to stop.")
                    show(port)

        server = DashboardServer(uvicorn.Config("app:app", host=HOST, port=port))
        try:
            server.run(sockets=[listener])
        except KeyboardInterrupt:
            return 0
        return 0 if server.started else 1


if __name__ == "__main__":
    raise SystemExit(main())
