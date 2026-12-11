import socket
import json
from ur_dashboard import URDashboard

from config import (
    PI_SERVER_HOST,
    PI_SERVER_PORT,
    UR_IP,
    UR_DASHBOARD_PORT,
    UR_PROGRAM_PATH,
    RETURN_TRAY_PROGRAM_PATH
)


def send_response(connection, response):
    """Send one JSON line to the Pi. Returns False if the Pi is gone."""
    try:
        connection.sendall((json.dumps(response) + "\n").encode("utf-8"))
        print("Response sent to Raspberry Pi:", response)
        return True
    except OSError as error:
        print("Could not send to Raspberry Pi:", error)
        return False


def process_order(order, ur_dashboard, connection):
    table = order.get("table")
    sandwich = order.get("sandwich")

    if table is None or sandwich is None:
        print("Invalid order: table or sandwich missing.")
        send_response(connection, {
            "table": table,
            "sandwich": sandwich,
            "status": "failed",
            "error": "Missing order data"
        })
        return

    print("\n--- NEW SANDWICH ORDER ---")
    print("Table:", table)
    print("Sandwich:", sandwich)

    # 1) Make the sandwich
    print("\nStarting deli.urp program...")
    completed = ur_dashboard.start_program(UR_PROGRAM_PATH)

    if not completed:
        print("UR program failed or didn't complete.")
        send_response(connection, {
            "table": table,
            "sandwich": sandwich,
            "status": "failed",
            "error": "UR program failed or didn't complete"
        })
        return

    print("Sandwich is on serving position, ready for pickup...")

    # Order result goes out NOW, right after the first program
    send_response(connection, {
        "table": table,
        "sandwich": sandwich,
        "status": "completed"
    })

    # 2) Return tray (the Pi receives these as logs)
    print("\nStarting return tray program...")
    send_response(connection, {
        "table": table,
        "sandwich": sandwich,
        "status": "log",
        "message": "Return tray program started"
    })

    finished = ur_dashboard.start_program(RETURN_TRAY_PROGRAM_PATH)

    if not finished:
        print("Return tray program failed or didn't complete.")
        send_response(connection, {
            "table": table,
            "sandwich": sandwich,
            "status": "tray_failed",
            "error": "Return tray program failed or didn't complete"
        })
        return

    print("Return tray program completed! Ready for next order...")
    send_response(connection, {
        "table": table,
        "sandwich": sandwich,
        "status": "log",
        "message": "Return tray program completed, ready for next order"
    })


def start_server():
    ur_dashboard = URDashboard(UR_IP, UR_DASHBOARD_PORT)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((PI_SERVER_HOST, PI_SERVER_PORT))
    server.listen(5)

    print("Laptop TCP server started.")
    print(f"Listening on {PI_SERVER_HOST}:{PI_SERVER_PORT}")

    try:
        while True:
            connection, address = server.accept()
            print(f"\nRaspberry Pi connected: {address}")
            with connection:
                buffer = ""
                while True:
                    data = connection.recv(1024)
                    if not data:
                        print("Raspberry Pi disconnected.")
                        break

                    buffer += data.decode("utf-8")

                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        if not line.strip():
                            continue
                        try:
                            order = json.loads(line)
                            print("Received order:", order)
                            process_order(order, ur_dashboard, connection)
                        except (json.JSONDecodeError, TypeError, AttributeError) as error:
                            print("Invalid order message:", error)
                            send_response(connection, {
                                "status": "failed",
                                "error": "Invalid JSON message"
                            })

    except KeyboardInterrupt:
        print("\nStopping laptop server.")
    finally:
        server.close()
        print("Laptop TCP server stopped.")


if __name__ == "__main__":
    start_server()
