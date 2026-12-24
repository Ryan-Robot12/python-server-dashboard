from psutil._common import bytes2human
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.coordinate import Coordinate
from textual.widgets import DataTable, Label, Static
from etext2 import SMS_handler
from datetime import datetime as dt
import threading
import socket
import time
import os

ack_code = 0
ack_code = ack_code.to_bytes(4, "big")
correct_pw_code = 1
correct_pw_code = correct_pw_code.to_bytes(4, "big")
wrong_pw_code = 2
wrong_pw_code = wrong_pw_code.to_bytes(4, "big")
TEST_MODE = True
OFFLINE_MODE = False
DEBUG_MODE = True

def recv_exact(sock, size, is_debug=False):
    data = bytearray()
    while len(data) < size:
        # if not is_debug:
        #     debug_send_msg(f"waiting for {size - len(data)} bytes")
        chunk = sock.recv(size - len(data))
        if not chunk:
            print("Connection closed")
            return None
        data.extend(chunk)
    return bytes(data)

def handle_bytesize_check(sock, size: int, timeout=3, is_debug=False):
    if size == 0:
        return False
    size = size.to_bytes(4, "big")
    valid = False
    tries = 0
    while not valid and tries < timeout:
        print(f"sending: {int.from_bytes(size, byteorder="big")}")
        sock.sendall(size)
        # print("listening..")
        result = recv_exact(sock, 4, is_debug=is_debug)
        print(f"received: {int.from_bytes(result, byteorder="big")}, matches={result == size}")
        valid = result == size
        if valid:
            print("result matched, sending ack")
            sock.sendall(ack_code)
            print("handle bytesize out2")
            return valid
        else:
            print("result did not match, sending no ack")
            sock.sendall(wrong_pw_code)
            tries += 1
    if not valid:
        print("tried three times, no match :( sad")
    # print("handle bytesize out")
    return valid

debug_sock = None
debug_connected = False
if DEBUG_MODE:
    HOST = "localhost"
    PORT = 64570

    debug_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    print(f"attempting to connect to {HOST}:{PORT}")
    debug_sock.connect((HOST, PORT))
    # print("sending")
    debug_sock.sendall("debugger".encode())
    # print("listening")
    res = recv_exact(debug_sock, 4, is_debug=True)
    # print(f"received: {res}")
    if res != ack_code:
        print("ERROR CONNECTING :(")
        print(f"received {res} instead of {ack_code}")
        exit(1)
    print("connected")
    debug_connected = True

def debug_send_msg(msg: str):
    if DEBUG_MODE:
        handle_bytesize_check(debug_sock, len(msg), is_debug=True)
        msg = msg.encode()
        debug_sock.sendall(msg)

if not TEST_MODE:
    os.chdir("/home/---/client")

correct_pw = 1
correct_pw = correct_pw.to_bytes(4, "big")
wrong_pw = 2
wrong_pw = wrong_pw.to_bytes(4, "big")
ack = 0
ack = ack.to_bytes(4, "big")

# structuring data
# 6 blobs (messages) (cpu, mem, disc, network, active connections, docker)

# GOOD
# overall_percent, per_core_percent, freq
# cpu blob (34 + (numlogicalcores * 8) bytes):
# 0x01 {8 bytes of overall cpu usage percent} {2 bytes num logical cores} {numlogicalcores * 8 bytes of cpu percent} {16 bytes of cpu freq}

# GOOD
# total_physical, total_in_use, swap_total, swap_used
# memory blob (167 bytes, enough for 512 gb of memory's data lmao):
# 0x02 0x01 {39 bytes of total mem available} 0x00 0x00 0x02 {39 bytes of total memory in use} 0x00 0x00 0x03 {39 bytes of total swap memory in use} 0x00 0x00 0x04 {39 bytes of total swap memory in use} 0x00 0x00

# GOOD
# name, total_storage, total_used_storage, dread_bytes, dwritten_bytes
# disk blob (8 + (238 * num disks) total bytes):
# 0x03 0x01 {4 byte number of disks} 0x00 0x00 (repeat per disk) {4 byte disk number} {32 byte disk name} {64 byte total storage} {64 byte used storage} {36 bytes for delta_read, delta_written} 0x00 0x00

# GOOD
# name, delta_sent, delta_received
# network blob (8 + (142 * num nics) total bytes):
# 0x04 0x01 {4 byte number of nics} 0x00 0x00 (repeat per nic) {4 byte nic number} {64 byte nic name} {36 byte sent/recv} 0x00 0x00

# GOOD
# remote_addr, status, pid, name
# connections blob (16 + (174 * num connections) total bytes):
# 0x05 0x01 {12 byte number of connections} 0x00 0x00 (repeat per connection) {12 byte connection number} {64 byte remote address} {32 byte status} {32 byte pid} {32 byte app name} 0x00 0x00

# GOOD
# image_name, container_name, status
# docker blob (8 + (326 * num containers) bytes):
# 0x06 0x01 {4 byte number of containers} 0x00 0x00 (per container) {4 byte container number} {128 byte image} {128 byte container name} {64 byte status} 0x00 0x00

# CPU
# psutil.cpu_percent(percpu=True) gives cpu usage as a list of 0-100%
# psutil.cpu_count(logical=True/False) should be run once, returns a number
# psutil.cpu_freq(percpu=False) returns x, x.current = current freq, x.min = min freq, x.max = max freq

# memory
# psutil.virtual_memory() returns x, x.total= total physical bytes, x.available = free bytes, x.percent = percent usage
# psutil.swap_memory() returns x, see above line, x.sin = bytes swapped in, x.sout = bytes swapped out

# disk
# psutil.disk_usage(path) gives storage usage for a given path
# _, _, read1, write1, readtime1, writetime1 = psutil.disk_io_counters(perdisk=True)["PhysicalDrive1"]
# time.sleep(1)
# _, _, read2, write2, readtime2, writetime2 = psutil.disk_io_counters(perdisk=True)["PhysicalDrive1"]
# (x2 - x1) gives disk read/write speed and time

# network
# sent, recv, psent, precv, errin, errout, din, dout = psutil.net_io_counters()
# time.sleep(1)
# sent2, recv2, psent2, precv2, errin2, errout2, din2, dout2 = psutil.net_io_counters()
# x2 - x gives stuff

def unpack_int(b):
    return int.from_bytes(b, byteorder="big", signed=False)

def unpack_string(b: bytes):
    return b.decode().rstrip("\x00")

def unpack_cpu_bytes(raw_bytes):
    if len(raw_bytes) == 0:
        print("empty bytes")
        return None
    if raw_bytes[0] != 0x01:
        print("wrong chunk of data")
        return None
    try:
        #overall_percent, per_core_percent, logical_cores, physical_cores, freq
        indiv_core_percents = []
        num_logical_cores = unpack_int(raw_bytes[9:11])
        # print(num_logical_cores)
        for i in range(num_logical_cores):
            indiv_core_percents.append(unpack_int(raw_bytes[11 + (i * 8):11 + ((i + 1) * 8)]))
        return {
            "overall_percent": unpack_int(raw_bytes[1:9]),
            "logical_cores": num_logical_cores,
            "per_core_percent": indiv_core_percents,
            "freq": unpack_int(raw_bytes[11 + num_logical_cores * 8:27 + num_logical_cores * 8])
        }
    except IndexError:
        print("invalid data format")
        return None

def unpack_memory_bytes(raw_bytes):
    if len(raw_bytes) == 0:
        print("empty bytes")
        return None
    if raw_bytes[0] != 0x02:
        print("wrong chunk of data")
        return None
    try:
        # total_physical, total_in_use, swap_total, swap_used
        return {
            "total_physical": unpack_int(raw_bytes[1:21]),
            "total_in_use": unpack_int(raw_bytes[21:41]),
            "swap_total": unpack_int(raw_bytes[41:61]),
            "swap_used": unpack_int(raw_bytes[61:81])
        }
    except IndexError:
        print("invalid data format")
        return None

def unpack_disks_bytes(raw_bytes):
    if len(raw_bytes) == 0:
        print("empty bytes")
        return None
    if raw_bytes[0] != 0x03:
        print("wrong chunk of data")
        return None
    if raw_bytes[1] != 0x01:
        print("invalid format")
        return None
    disks = []
    num_disks = unpack_int(raw_bytes[2:6])
    print(f"unpacking {num_disks} disks")
    for i in range(num_disks):
        try:
            raw_data = raw_bytes[8 + (238 * i):8 + (238 * (i + 1))]
        except IndexError:
            print("invalid data, returning with what we had already")
            return disks
        num = unpack_int(raw_data[:4])
        if num != i:
            print("invalid data, returning with what we had already2")
            return disks

        name = unpack_string(raw_data[4:36])
        total_storage = unpack_int(raw_data[36:100])
        total_used = unpack_int(raw_data[100:164])
        delta_read = unpack_int(raw_data[164:200])
        delta_written = unpack_int(raw_data[200:236])
        # ending = unpack_int(raw_data[237:])
        # print(name, total_storage, total_used, delta_read, delta_written)
        disks.append({
            "name": name,
            "total_storage": total_storage,
            "total_used_storage": total_used,
            "dread_bytes": delta_read,
            "dwritten_bytes": delta_written
        })
    print(f"successfully unpacked {len(disks)} disks")
    return disks

def unpack_nic_bytes(raw_bytes):
    if len(raw_bytes) == 0:
        print("empty bytes")
        return None
    if raw_bytes[0] != 0x04:
        print("wrong chunk of data")
        return None
    if raw_bytes[1] != 0x01:
        print("invalid format")
        return None
    nics = []
    num_nics = unpack_int(raw_bytes[2:6])
    print(f"unpacking {num_nics} nics")
    for i in range(num_nics):
        try:
            raw_data = raw_bytes[8 + (142 * i):8 + (142 * (i + 1))]
        except IndexError:
            print("invalid data, returning with what we had already")
            return nics
        num = unpack_int(raw_data[:4])
        if num != i:
            print(num, i)
            print("invalid data, returning with what we had already2")
            return nics
        name = unpack_string(raw_data[4:68])
        delta_sent = unpack_int(raw_data[68:104])
        delta_recv = unpack_int(raw_data[104:140])
        # ending = unpack_string(raw_data[140:])
        nics.append({
            "name": name,
            "delta_sent": delta_sent,
            "delta_received": delta_recv
        })
    print(f"successfully unpacked {len(nics)} nics")
    return nics

def unpack_connections_bytes(raw_bytes):
    if len(raw_bytes) == 0:
        print("empty bytes")
        return None
    if raw_bytes[0] != 0x05:
        print("wrong chunk of data")
        return None
    if raw_bytes[1] != 0x01:
        print("invalid format")
        return None
    connections = []
    num_connections = unpack_int(raw_bytes[2:14])
    print(f"unpacking {num_connections} connections")
    for i in range(num_connections):
        try:
            raw_data = raw_bytes[16 + (174 * i):16 + (174 * (i + 1))]
        except IndexError:
            print("invalid data, returning with what we had already")
            return connections
        # print(len(raw_data))
        # print("raw", str(raw_data)[2:-2].replace("\\x", " ").strip())
        num = unpack_int(raw_data[:12])
        if i != num:
            print("invalid data, returning with what we had already2")
            return connections
        remote_addr = unpack_string(raw_data[12:76])
        status = unpack_string(raw_data[76:108])
        pid = unpack_int(raw_data[110:140])
        app_name = unpack_string(raw_data[140:172])
        connections.append({
            "remote_addr": remote_addr,
            "status": status,
            "pid": pid,
            "name": app_name
        })
    print(f"unpacked {len(connections)} connections successfully")
    return connections

def unpack_docker_bytes(raw_bytes):
    if len(raw_bytes) == 0:
        print("empty bytes")
        return None
    if raw_bytes[0] != 0x06:
        print("wrong chunk of data")
        return None
    if raw_bytes[1] != 0x01:
        print("invalid format")
        return None
    containers = []
    num_containers = unpack_int(raw_bytes[2:6])
    debug_send_msg(f"unpacking {num_containers} containers")
    for i in range(num_containers):
        # should be
        # 326 total bytes
        # {4 byte number} {128 byte string} {128 byte string} {64 byte string} 0x0 0x0
        try:
            raw_data = raw_bytes[8 + (326 * i):8 + (326 * (i + 1))]
        except IndexError:
            debug_send_msg("invalid data, returning with what we had already")
            return containers
        num = unpack_int(raw_data[:4])
        if i != num:
            debug_send_msg("invalid data, returning with what we had already2")
            return containers
        image_name = unpack_string(raw_data[4:132])
        container_name = unpack_string(raw_data[132:260])
        status = unpack_string(raw_data[260:324])
        containers.append({
            "image_name": image_name,
            "container_name": container_name,
            "status": status
        })
    debug_send_msg(f"unpacked {len(containers)} containers successfully")
    return containers

def diff(list1, list2):
    return [i for i in list1 if i not in list2]

class Client(App):
    CSS = """
    Screen {
        layout: vertical;
        offset: 0 0
    }

    .section {
        height: 1fr;
        border: solid $accent;
        margin: 1;
    }

    .section-title {
        text-style: bold;
        background: $boost;
        padding: 0 1;
        height: 2;
    }

    DataTable {
        height: 1fr;
    }
    """
    def __init__(self, host, port, passwd):
        self._host = host
        self._port = port
        self._passwd = passwd
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind((self._host, self._port))
        self.sock.listen()
        self.active_connection = None
        self._thread = threading.Thread(target=self.handle_server_conn_stuff)
        self._thread.start()
        self.cpu_data = None
        self.mem_data = None
        self.disks_data = None
        self.nic_data = None
        self.connections_data = None
        self.docker_data = None
        self.tick_data = None
        self.last_disks = None
        self.last_nic = None
        self.last_connections = None
        self.last_docker = None
        self.new_cpu = False
        self.new_mem = False
        self.new_disks = False
        self.new_nics = False
        self.new_connections = False
        self.new_docker = False
        self.new_tick_data = False
        self.lock = threading.Lock()
        super().__init__()
        self._last_message_sent = time.time() - (100 * 60)
        self._last_update_ui_crash = time.time() - (100 * 60)
        self._last_handleconn_message_sent = time.time() - (100 * 60)
        if not OFFLINE_MODE:
            self.text_handler = SMS_handler.EmailHandler("------", "1234")
            self.text_handler.send_message("-----", "Hello! server up :3")

        debug_send_msg("hello world!")
        print("signed in to all necessary things and ready to go!")

    def compose(self) -> ComposeResult:
        yield Static()
        yield Static()
        yield Label("       CPU: 0%    Freq: 0MHz", id="main_cpu")
        yield Label("       Core 0: 0%", id="per_core")
        yield Label("       Memory: 0.0GB / 0.0GB    Swap: 0.0GB/0.0GB", id="memory")
        yield Label("       Tick time: 0ms      Server Tick Time: 0ms", id="tick_time")

        with Horizontal():
            yield self.make_table("Disks", ["Filler", "Disk", "Δ Read", "Δ Written"], widths=[5, None, None, None])
            yield self.make_table("Network", ["Interface", "Δ Sent", "Δ Received"], widths=[None, 14, None])

        with Horizontal():
            yield self.make_table("Connections", ["Filler", "Name", "Remote Address", "Status", "PID"], widths=[5, 25, 35, None, None])
            yield self.make_table("Docker", ["Container Name", "Image", "Status"])

        self.set_interval(1 if TEST_MODE else 10, self.update_ui)

    def make_table(self, title: str, columns: list, widths: list=None):
        if widths is not None:
            if type(widths) != list or len(widths) != len(columns):
                raise IndexError("Length of widths must match width of columns!")
        if widths is None:
            widths = [None] * len(columns)
        table = DataTable(id=title.lower(), show_cursor=False)
        for i, col in enumerate(columns):
            table.add_column(col, key=col.split()[-1].lower(), width=widths[i])
        # table.add_columns(*columns)
        table.border_title = title
        return table

    def update_ui(self):
        print("update_ui")
        if (time.time() - self._last_update_ui_crash) < 3600:
            print("skipping")
            return
        # print("update_ui()")
        data = [None, None, None, None, None, None, None]
        t1 = time.time()
        try:
            with self.lock:
                if self.new_cpu:
                    data[0] = self.cpu_data
                    self.new_cpu = False
                if self.new_mem:
                    data[1] = self.mem_data
                    self.new_mem = False
                if self.new_disks:
                    data[2] = self.disks_data
                    self.new_disks = False
                    # if self.last_disks is None:
                    #     data[2] = deepcopy(self.disks_data)
                    #     self.last_disks = self.disks_data
                    # else:
                    #     data[2] = diff(self.last_disks, self.disks_data)
                    # self.last_disks = self.disks_data
                if self.new_nics:
                    data[3] = self.nic_data
                    self.new_nics = False
                if self.new_connections:
                    data[4] = self.connections_data
                    self.new_connections = False
                if self.new_docker:
                    data[5] = self.docker_data
                    self.new_docker = False
                if self.new_tick_data:
                    data[6] = self.tick_data
                    self.new_tick_data = False

            if data[0] is not None:
                # new cpu data
                self.get_widget_by_id("main_cpu").update(f"       CPU: {data[0]['overall_percent']}%    Freq: {data[0]['freq']}")
                self.get_widget_by_id("per_core").update("       " + "".join(f"Core {num}: {freq}% " for num, freq in enumerate(data[0]['per_core_percent'])))
            if data[1] is not None:
                # new mem data
                self.get_widget_by_id("memory").update(f"       Memory: {bytes2human(data[1]['total_in_use'])} / {bytes2human(data[1]['total_physical'])}    Swap: {bytes2human(data[1]['swap_used'])} / {bytes2human(data[1]['swap_total'])}")
            if data[2] is not None:
                # new disks data
                table = self.get_widget_by_id("disks")
                if len(table.rows) > len(data[2]):
                    table.clear()
                if len(table.rows) < len(data[2]):
                    for disk in data[2]:
                        table.add_row("", disk["name"], disk["dread_bytes"], disk["dwritten_bytes"], key=disk["name"])
                else:
                    for i, disk in enumerate(data[2]):
                        # name, dread_bytes, dwritten_bytes
                        table.update_cell(disk["name"], "read", bytes2human(disk["dread_bytes"]) + ("b/s" if disk["dread_bytes"] >= 1024 else "/s"))
                        table.update_cell(disk["name"], "written", bytes2human(disk["dwritten_bytes"]) + ("b/s" if disk["dwritten_bytes"] >= 1024 else "/s"))
                table.sort("read", reverse=True)
            if data[3] is not None:
                # new nics data
                table = self.get_widget_by_id("network")
                if len(table.rows) > len(data[3]):
                    table.clear()
                if len(table.rows) < len(data[3]):
                    for nic in data[3]:
                        table.add_row(nic["name"], nic["delta_sent"], nic["delta_received"], key=nic["name"])
                else:
                    for i, nic in enumerate(data[3]):
                        # name, dread_bytes, dwritten_bytes
                        table.update_cell(nic["name"], "sent", bytes2human(nic["delta_sent"]) + ("b/s" if nic["delta_sent"] > 1024 else "/s"))
                        table.update_cell(nic["name"], "received", bytes2human(nic["delta_received"]) + ("b/s" if nic["delta_received"] > 1024 else "/s"))
                table.sort("received", reverse=True)
            if data[4] is not None:
                # new connections data
                table = self.get_widget_by_id("connections")
                #  "remote_addr": remote_addr,
                #             "status": status,
                #             "pid": pid,
                #             "name"
                if len(table.rows) > len(data[4]):
                    table.clear()
                if len(table.rows) < len(data[4]):
                    # TODO: this is very bad lmao
                    table.clear()
                    for conn in data[4]:
                        table.add_row("", conn["name"], conn["remote_addr"], conn["status"], conn["pid"])
                else:
                    # TODO: add support for removing connections
                    for i, conn in enumerate(data[4]):
                        # name, dread_bytes, dwritten_bytes
                        table.update_cell_at(Coordinate(i, 1), conn["name"])
                        table.update_cell_at(Coordinate(i, 2), conn["remote_addr"])
                        table.update_cell_at(Coordinate(i, 3), conn["status"])
                        table.update_cell_at(Coordinate(i, 4), conn["pid"])
                table.sort("address", reverse=True)
            if data[5] is not None:
                # new docker data
                table = self.get_widget_by_id("docker")
                if len(table.rows) > len(data[5]):
                    table.clear()
                if len(table.rows) < len(data[5]):
                    # TODO: this is very bad lmao
                    table.clear()
                    for container in data[5]:
                        table.add_row(container["container_name"], container["image_name"], container["status"])
                else:
                    # TODO: add support for removing containers
                    for i, container in enumerate(data[5]):
                        # name, dread_bytes, dwritten_bytes
                        table.update_cell_at(Coordinate(i, 0), container["container_name"])
                        table.update_cell_at(Coordinate(i, 1), container["image_name"])
                        table.update_cell_at(Coordinate(i, 2), container["status"])
            t2 = time.time()
            self.get_widget_by_id("tick_time").update(f"       Tick time: {round((t2 - t1) * 1000)}ms      Server Tick Time: {data[6]}ms")

        except Exception as e:
            print(f"HELP ME AH CRASHED: {e}")
            self._last_update_ui_crash = time.time()
            with open(dt.now().isoformat().replace(":", "colon"), "w") as file:
                file.write("CRASHED WITH MESSAGE: " + str(e) + ", error type: " + str(type(e)))
            if not OFFLINE_MODE:
                if (time.time() - self._last_message_sent) > 3600:
                    print("sending msg")
                    self.text_handler.send_message("-----", f"update_ui crashed with error message: {str(e)}")
                    self._last_message_sent = time.time()
        # print("end of update_ui")

    def handle_bytesize_check(self):
        if self.active_connection is None:
            print("active connection is none you dumbass")
            return -1
        result = 0
        size = -1
        msg = -1
        bypass_initial_read = False
        while result != ack:
            # print("h_attempting to check byte size")
            if bypass_initial_read:
                # shhhh i know this is scuffed
                size = result
                bypass_initial_read = False
            else:
                try:
                    # print("h_listening..")
                    msg = recv_exact(self.active_connection, 4)  # 2
                except ConnectionResetError:
                    print("h_whoopsie disconnected")
                    self.active_connection = None
                    return -1

            if not msg:
                self.active_connection = None
                return -1
            if msg == ack:
                # print("h_received ack, exiting..")
                return size
            else:
                size = msg
            # print(f"h_received: {int.from_bytes(msg, byteorder="big")}, raw={msg}, checking by sending")
            res = self.active_connection.sendall(msg)  # 3
            # print("h_res:", res)
            if res:
                print("h_err sending, closing..")
                self.active_connection = None
                return -1
            time.sleep(0.1)
            # print("h_listening for ack")
            result = recv_exact(self.active_connection, 4)
            # print(f"h_received: {int.from_bytes(result, byteorder="big")}, matches={result == ack}")
            if result != ack:
                bypass_initial_read = True

        return int.from_bytes(size, byteorder="big")

    def parse_chunk(self, chunk: bytes):
        code = chunk[0]
        if code == 0x1:
            return 1, unpack_cpu_bytes(chunk)
        elif code == 0x2:
            return 2, unpack_memory_bytes(chunk)
        elif code == 0x3:
            return 3, unpack_disks_bytes(chunk)
        elif code == 0x4:
            return 4, unpack_nic_bytes(chunk)
        elif code == 0x5:
            return 5, unpack_connections_bytes(chunk)
        elif code == 0x6:
            return 6, unpack_docker_bytes(chunk)
        elif code == 0x7:
            try:
                return 7, unpack_int(chunk[1:17])
            except IndexError:
                return None
        return None

    def handle_connection(self):
        if self.active_connection is None:
            print("active connection is none you dumbass")
            return -1
        """
        this method assumes you have already sent the client the correct_pw code
        :param connection: socket connection
        """
        while True:
            sizeof_data_to_recv = self.handle_bytesize_check()
            if sizeof_data_to_recv == -1:
                print("server vanished, goodbye")
                debug_send_msg("server disconnected")
                self.active_connection = None
                break
            # print(f"receiving {sizeof_data_to_recv} bytes")
            debug_send_msg(f"handle_connection waiting for {sizeof_data_to_recv} bytes")
            data = recv_exact(self.active_connection, sizeof_data_to_recv)
            # print(f"received: {data} with length {len(data)}")
            code, parsed = self.parse_chunk(data)
            debug_send_msg(f"received chunk: {code}")
            debug_send_msg(f"parsed: {parsed}")
            if parsed is None:
                if not OFFLINE_MODE and self._last_handleconn_message_sent + 3600 < time.time():
                    debug_send_msg(f"handle_connection was unable to parse data for some reason, raw={data}")
                    self.text_handler.send_message("-----", "handle_connection was unable to parse data :(")
                    self._last_handleconn_message_sent = time.time()
                continue
            if code == 0x1:
                with self.lock:
                    debug_send_msg("new cpu data")
                    self.new_cpu = True
                    self.cpu_data = parsed
            elif code == 0x2:
                with self.lock:
                    debug_send_msg("new memory data")
                    self.new_mem = True
                    self.mem_data = parsed
            elif code == 0x3:
                with self.lock:
                    debug_send_msg("new disks data")
                    self.new_disks = True
                    self.disks_data = parsed
            elif code == 0x4:
                with self.lock:
                    debug_send_msg("new nics data")
                    self.new_nics = True
                    self.nic_data = parsed
            elif code == 0x5:
                with self.lock:
                    debug_send_msg("new connections data")
                    self.new_connections = True
                    self.connections_data = parsed
            elif code == 0x6:
                with self.lock:
                    debug_send_msg("new docker data")
                    self.new_docker = True
                    self.docker_data = parsed
            elif code == 0x7:
                with self.lock:
                    self.new_tick_data = True
                    self.tick_data = parsed
            # print(f"parsed: {parsed}\n------------")
            self.active_connection.sendall(ack)

    def handle_server_conn_stuff(self):
        try:
            while True:
                try:
                    debug_send_msg(f"listening on {self._host}:{self._port}")
                    print(f"listening on {self._host}:{self._port}")
                    connection, address = None, None
                    while connection is None and address is None:
                        connection, address = self.sock.accept()
                    with connection:
                        debug_send_msg(f"connected to from {address}!")
                        print(f"connected to from {address}")
                        data = connection.recv(len(self._passwd))
                        if not data:
                            # print("client disconnected, closing..")
                            break
                        if data != self._passwd:
                            connection.sendall(wrong_pw)
                            print(f"client sent {data} instead of the right password, what a silly goose")
                            break
                        print(f"received correct password, proceeding as ordered")
                        connection.sendall(correct_pw)
                        data = connection.recv(4)
                        # print(f"this msg should be ack: {int.from_bytes(data, byteorder="big")}")
                        if data != ack:
                            print("not ack :(")
                            break
                        res = connection.sendall(ack)
                        if res:
                            print("goodbye client :(")
                            break
                        self.active_connection = connection
                        self.handle_connection()
                        debug_send_msg("handle_connection out, server gone, re-looping")
                        self.active_connection = None
                except KeyboardInterrupt:
                    print("ctrl+c, exiting..")
                except Exception as e:
                    print("ERROR:", e)
                    if not OFFLINE_MODE:
                        if (time.time() - self._last_message_sent) > 3600:
                            debug_send_msg("sending text due to crash: " + str(e))
                            self.text_handler.send_message("-----", f"HELP ME AH CRASHED: {str(e)}")
                            self._last_message_sent = time.time()
                    print("waiting...")
                    time.sleep(3600)
                    # for i in range(3600):
                    #     print("w..a..i..t..i..n..g")
                    #     time.sleep(1)
                    print("AGAIN!")
        except KeyboardInterrupt:
            print("ctrl+c, exiting..")

try:
    if TEST_MODE:
        client = Client(socket.gethostbyname("localhost"), 65469, b"penis")
        client.run()
    else:
        client = Client(socket.gethostbyname("192.168.0.169"), 65469, b"penis")
        client.run()
except KeyboardInterrupt:
    print("ctrl+c, exiting..")
# client.handle_server_conn_stuff()
