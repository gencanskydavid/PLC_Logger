import socket
import structures


ClientSocket = socket.socket()
host = '127.0.0.1'
port = 50000

print('Waiting for connection')
try:
    ClientSocket.connect((host, port))
except socket.error as e:
    print(str(e))


while True:
    input_string = input("Enter a list of elements separated by space [first: data, second: process, third: event "
                         "no., fourth: model no.]:")
    userList = input_string.split()
    data = [int(i) for i in userList]
    if structures.DEVICE_DATA["encoding"] == "string":
        Cmd = ",".join(str(d) for d in data)
        Cmd += structures.DEVICE_DATA["delimiter"]
        Cmd = Cmd.encode(encoding='ascii')
    else:
        Cmd = b"".join(int.to_bytes(d,
                                    length=2,
                                    byteorder=structures.DEVICE_DATA["byteorder"],
                                    signed=structures.DEVICE_DATA["signed"])
                       for d in data)

        print("Send: ", Cmd)
    ClientSocket.send(Cmd)
    Response = ClientSocket.recv(6)
    print("Response: ", Response)
