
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


def process_order(order, ur_dashboard):

    table = order.get("table")
    sandwich = order.get("sandwich")

    if table is None or sandwich is None:
        print("Invalid order: table or sandwich missing.")

        return {
            "table": table,
            "sandwich": sandwich,
            "status": "failed",
            "error": "Missing order data"
        }

    print("\n--- NEW SANDWICH ORDER ---")
    print("Table:", table)
    print("Sandwich:", sandwich)

    # Start UR program and wait for completion
    print("\nStarting deli.urp program...")
    completed = ur_dashboard.start_program(UR_PROGRAM_PATH)

    if not completed:
        print("UR program failed or didnt' complete.")

        return {
            "table": table,
            "sandwich": sandwich,
            "status": "failed",
            "error": "UR program failed or didn't complete"
        }

    print("Sandwich is on serving position, ready for pickup...")

    # start return tray program before accepting new orders
    print("\nStarting return tray program...")
    finished = ur_dashboard.start_program(RETURN_TRAY_PROGRAM_PATH)
    if not finished:
        print("Return tray program failed or didn't complete.")

        return {
            "table": table,
            "sandwich": sandwich,
            "status": "failed",
            "error": "Return tray program failed or didn't complete"
        }

    print("Return tray program completed! Ready for next order...")

    return {
        "table": table,
        "sandwich": sandwich,
        "status": "completed"
    }

# start TCP server to listen for incoming orders from RaspberryPi
def start_server():

    ur_dashboard = URDashboard(
        UR_IP,
        UR_DASHBOARD_PORT
    )

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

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
                        break

                    buffer += data.decode("utf-8")

                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        if not line:
                            continue
                        try:
                            order = json.loads(line)
                            print("Received order:", order)
                            response = process_order(
                                order,
                                ur_dashboard
                            )

                        except (json.JSONDecodeError, TypeError) as error:
                            print("Invalid order message:", error)
                            response = {
                                "status": "failed",
                                "error": "Invalid JSON message"
                            }
                        # Send result back to Raspberry Pi
                        response_data = (
                            json.dumps(response) + "\n"
                        )
                        connection.sendall(
                            response_data.encode("utf-8")
                        )
                        print("Response sent to Raspberry Pi:", response)

    except KeyboardInterrupt:
        print("\nStopping laptop server.")

    finally:
        server.close()
        print("Laptop TCP server stopped.")


if __name__ == "__main__":
    start_server()

'''
programState	PLAYING	-> Ohjelma suoritetaan
programState	STOPPED	-> Ohjelma ei ole käynnissä
programState	PAUSED	-> Ohjelma on tauolla
running	Program running: true/false	Kertoo suoritus- tai ajotilasta
robotmode	Robotmode: RUNNING jne.	Robotin toimintatila
'''