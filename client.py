import socket
import threading
import time
from modules.core import settings

ClientSocket = socket.socket()
host = '127.0.0.1'
port = 4097

print('Waiting for connection')
try:
    ClientSocket.connect((host, port))
except socket.error as e:
    print(str(e))


def send_periodic_message():
    # Define the message you want to send periodically
    input_string = "12 34 56 78"  # Example data
    userList = input_string.split()
    data = [int(i) for i in userList]

    if settings.DEVICE == "robot":
        Cmd = ",".join(str(d) for d in data)
        Cmd += '\r'
        Cmd = Cmd.encode(encoding='ascii')
    elif settings.DEVICE == "plc_omron":
        Cmd = b"".join(int.to_bytes(d,
                                    length=1,
                                    byteorder="little",
                                    signed=False)
                       for d in data)
    else:
        Cmd = b"".join(int.to_bytes(d,
                                    length=2,
                                    byteorder="little",
                                    signed=False)
                       for d in data)

    print("Send: ", Cmd)
    try:
        ClientSocket.send(Cmd)
        Response = ClientSocket.recv(6)
        print("Response: ", Response)
    except Exception as e:
        print(f"Send failed: {e}")
        return False
    return True

# Start sending periodic messages
try:
    while True:
        if not send_periodic_message():
            break
        time.sleep(5.0)  # Interval in seconds
except KeyboardInterrupt:
    print("Stopped by user")
finally:
    ClientSocket.close()
