import socket
import time

ack_code = 0
ack_code = ack_code.to_bytes(4, "big")
correct_pw_code = 1
correct_pw_code = correct_pw_code.to_bytes(4, "big")
wrong_pw_code = 2
wrong_pw_code = wrong_pw_code.to_bytes(4, "big")
HOST = "localhost"
PORT = 64570

def recv_exact(conn: socket.socket, size: int):
    data = bytearray()
    while len(data) < size:
        # print(f"waiting for {size - len(data)} more bytes..\n")
        chunk = conn.recv(size - len(data))
        if not chunk:
            print("Connection closed")
            return None
        data.extend(chunk)
    return bytes(data)

def handle_bytesize_check(conn: socket.socket):
    result = 0
    size = -1
    msg = -1
    bypass_initial_read = False
    while result != ack_code:
        # print("h_attempting to check byte size")
        if bypass_initial_read:
            # shhhh i know this is scuffed
            size = result
            bypass_initial_read = False
        else:
            try:
                # print("h_listening..")
                msg = recv_exact(conn, 4)  # 2
            except ConnectionResetError:
                # print("h_whoopsie disconnected")
                return -1

        if not msg:
            return -1
        if msg == ack_code:
            # print("h_received ack, exiting..")
            return size
        else:
            size = msg
        # print(f"h_received: {int.from_bytes(msg, byteorder='big')}, raw={msg}, checking by sending")
        res = conn.sendall(size)  # 3
        # print("h_res:", res)
        if res:
            # print("h_err sending, closing..")
            return -1
        time.sleep(0.1)
        # print("h_listening for ack")
        result = recv_exact(conn, 4)
        # print(f"h_received: {int.from_bytes(result, byteorder='big')}, raw={result}, matches={result == ack_code}")
        if result != ack_code:
            bypass_initial_read = True

    return int.from_bytes(size, byteorder="big")

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.bind((HOST, PORT))
print(f"listening on {HOST}:{PORT}")
sock.listen()
connection, address = None, None
while connection is None and address is None:
    connection, address = sock.accept()
print("waiting..\n")
res = recv_exact(connection, 8)
if not res:
    print("connection closed")
    exit(1)
print("got conn:", res.decode())
if res != "debugger".encode():
    print("invalid :(")
    exit(1)
print("sending")
connection.sendall(ack_code)
print("debug stream:")
while True:
    size = handle_bytesize_check(connection)
    # print(f"waiting for message of {size} bytes")
    if size < 0 or size is None:
        print("d/c'd :(")
        exit(1)
    msg = recv_exact(connection, size)
    if msg is None:
        print("d/c'd (2) :(")
        exit(1)
    print(msg.decode())
