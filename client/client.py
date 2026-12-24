from textual.widgets._data_table import CellDoesNotExist, RowDoesNotExist
from textual.widgets import DataTable, Label, Static
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from psutil._common import bytes2human
from datetime import datetime as dt
from etext2 import SMS_handler
import threading
import socket
import time
import os

# back and forth communication stuff
ack_code = 0
ack_code = ack_code.to_bytes(4, "big")
correct_pw = 1
correct_pw = correct_pw.to_bytes(4, "big")
wrong_pw = 2
wrong_pw = wrong_pw.to_bytes(4, "big")

# helpful stuff for me as i'm working on this
# if this is true, runs on localhost instead of server ips
# yes its stupid shhh
TEST_MODE = True
# if this is true, will not use etext2 to send text messages
OFFLINE_MODE = True
# if this is true, will use debug_send_msg(str)
DEBUG_MODE = True

# helper function to receive exactly {size} bytes or die waiting :)
def recv_exact(sock, size):
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            print("Connection closed")
            return None
        data.extend(chunk)
    return bytes(data)

# helper function to send messages to the debugger
def handle_bytesize_check(sock, size: int, timeout=3):
    if size == 0:
        return False
    size = size.to_bytes(4, "big")
    valid = False
    tries = 0
    while not valid and tries < timeout:
        # print(f"sending: {int.from_bytes(size, byteorder="big")}")
        sock.sendall(size)
        # print("listening..")
        result = recv_exact(sock, 4)
        # print(f"received: {int.from_bytes(result, byteorder="big")}, matches={result == size}")
        valid = result == size
        if valid:
            # print("result matched, sending ack")
            sock.sendall(ack_code)
            # print("handle bytesize out2")
            return valid
        else:
            # print("result did not match, sending no ack")
            sock.sendall(wrong_pw)
            tries += 1
    if not valid:
        debug_send_msg("tried three times, no match :( sad")
    # print("handle bytesize out")
    return valid

# debug mode stuff
debug_sock = None
debug_connected = False
if DEBUG_MODE:
    HOST = "localhost"
    PORT = 64570

    # connect to debugger
    debug_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    print(f"attempting to connect to {HOST}:{PORT}")
    debug_sock.connect((HOST, PORT))
    # print("sending")
    # make sure its the debugger lmao
    debug_sock.sendall("debugger".encode())
    # print("listening")
    res = recv_exact(debug_sock, 4)
    # print(f"received: {res}")
    if res != ack_code:
        print("ERROR CONNECTING :(")
        print(f"received {res} instead of {ack_code}")
        exit(1)
    print("connected")
    # literally peak programming
    debug_connected = True

# helper function to help with debugging :)
def debug_send_msg(msg: str):
    global DEBUG_MODE
    if DEBUG_MODE:
        try:
            handle_bytesize_check(debug_sock, len(msg))
            msg = msg.encode()
            debug_sock.sendall(msg)
        except Exception:
            DEBUG_MODE = False

# yes its scuffed shh
# i dunno how to use systemd
if not TEST_MODE:
    os.chdir("/home/dunno4321/client")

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

# helper function to make it easy to change communication protocol stuff
def unpack_int(b):
    return int.from_bytes(b, byteorder="big", signed=False)

# helper function to make it easy to change communication protocol stuff
def unpack_string(b: bytes):
    return b.decode().rstrip("\x00")

# helper function to make it easy to change communication protocol stuff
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

# helper function to make it easy to change communication protocol stuff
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

# helper function to make it easy to change communication protocol stuff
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
    # print(f"unpacking {num_disks} disks")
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
    # print(f"successfully unpacked {len(disks)} disks")
    return disks

# helper function to make it easy to change communication protocol stuff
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
    # print(f"unpacking {num_nics} nics")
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
    # print(f"successfully unpacked {len(nics)} nics")
    return nics

# helper function to make it easy to change communication protocol stuff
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
    # print(f"unpacking {num_connections} connections")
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
    # print(f"unpacked {len(connections)} connections successfully")
    return connections

# helper function to make it easy to change communication protocol stuff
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
    # debug_send_msg(f"unpacking {num_containers} containers")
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
    # debug_send_msg(f"unpacked {len(containers)} containers successfully")
    return containers

# helper function to determine whats new in the world of containers and connections
def diff(list1, list2):
    return [i for i in list1 if i not in list2]

# here we go
class Client(App):
    # i copied this from textual's examples :)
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
        """
        initializes the dashboard
        :param host: address to listen on
        :param port: port to listen on
        :param passwd: password to make sure the server is the server
        """
        self._host = host
        self._port = port
        self._passwd = passwd

        # listen on the host:port address
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind((self._host, self._port))
        self.sock.listen()
        self.active_connection = None

        # data about cpu/memory/disks/nics/connections/containers
        self.cpu_data = None
        self.mem_data = None
        self.disks_data = None
        self.nic_data = None
        self.connections_data = None
        self.docker_data = None
        # server tick time
        self.tick_data = 0
        # data about cpu/memory/disks/nics/connections/containers
        self.last_disks = []
        self.last_nic = []
        self.connections_keys = []
        self.last_connections = []
        self.last_docker = []
        # flags for update_ui
        self.new_cpu = False
        self.new_mem = False
        self.new_disks = False
        self.new_nics = False
        self.new_connections = False
        self.new_docker = False
        # lock because thread safety my beloved :)
        self.lock = threading.Lock()
        # thread so that ui stuff can be main threaded
        self._thread = threading.Thread(target=self.handle_server_conn_stuff)
        self._thread.start()

        # init textual stuff
        super().__init__()

        # stuff for sending texts
        self._last_message_sent = time.time() - (100 * 60)
        self._last_update_ui_crash = time.time() - (100 * 60)
        self._last_handleconn_message_sent = time.time() - (100 * 60)
        if not OFFLINE_MODE:
            # initialize text sending stuff if we're not in offline mode
            self.text_handler = SMS_handler.EmailHandler("------", "1234")
            self.text_handler.send_message("-----", "Hello! server up :3")

        # debug stuff :)
        debug_send_msg("hello world!")
        debug_send_msg("signed in to all necessary things and ready to go!")
        print("signed in to all necessary things and ready to go!")

    def compose(self) -> ComposeResult:
        """
        setup textual stuff for the command line ui
        :return: a ComposeResult for Textual
        """
        # extra empty labels because my screen is weird

        yield Static()
        yield Static()
        # labels for cpu, memory, and tick time data
        yield Label("       CPU: 0%    Freq: 0MHz", id="main_cpu")
        yield Label("       Core 0: 0%", id="per_core")
        yield Label("       Memory: 0.0GB / 0.0GB    Swap: 0.0GB/0.0GB", id="memory")
        yield Label("       Tick time: 0ms    Server Tick Time: 0ms", id="tick_time")

        with Horizontal():
            # filler column because my screen is weird lmao
            yield self.make_table("Disks", ["Filler", "Disk", "Δ Read", "Δ Written"], widths=[5, None, None, None])
            yield self.make_table("Network", ["Interface", "Δ Sent", "Δ Received"], widths=[None, 14, None])

        with Horizontal():
            # filler column because my screen is weird lmao
            yield self.make_table("Connections", ["Filler", "Name", "Remote Address", "Status", "PID"], widths=[5, 25, 35, None, None])
            yield self.make_table("Docker", ["Container Name", "Image", "Status"])

        # set an interval to call the update_ui function to, well, update the terminal ui
        self.set_interval(1 if TEST_MODE else 10, self.update_ui)

    def make_table(self, title: str, columns: list, widths: list=None):
        """
        creates and returns a textual DataTable with the columns and id=title.lower()
        :param title: title of the table
        :param columns: a list of columns to be in the table
        :param widths: the widths of each column, None for "fit width to data"
        :return: a DataTable object
        """
        # err checking yaay :)
        if widths is not None:
            if type(widths) != list or len(widths) != len(columns):
                raise IndexError("Length of widths must match width of columns!")
        if widths is None:
            widths = [None] * len(columns)
        # make the table
        table = DataTable(id=title.lower(), show_cursor=False)
        # oooo fancy
        table.zebra_stripes = True
        # add each column
        for i, col in enumerate(columns):
            table.add_column(col, key=col.split()[-1].lower(), width=widths[i])
        # table.add_columns(*columns)
        # dunno if this does anything tbh
        table.border_title = title
        return table

    def update_ui(self):
        """
        Updates the terminal ui
        """
        # print("update_ui")
        if (time.time() - self._last_update_ui_crash) < 3600:
            # print("skipping")
            return
        # print("update_ui()")
        # scuffed but i dont want to hold the lock for too long and delay handle_server_conn_stuff
        data = [None, None, None, None, None, None, None]
        # for tick time
        t1 = time.time()
        try:
            # thread safety yay
            with self.lock:
                # nothing special just getting all the data quickly and updating flags
                if self.new_cpu:
                    data[0] = self.cpu_data
                    self.new_cpu = False
                if self.new_mem:
                    data[1] = self.mem_data
                    self.new_mem = False
                if self.new_disks:
                    data[2] = self.disks_data
                    self.new_disks = False
                if self.new_nics:
                    data[3] = self.nic_data
                    self.new_nics = False
                if self.new_connections:
                    data[4] = self.connections_data
                    self.new_connections = False
                if self.new_docker:
                    data[5] = self.docker_data
                    self.new_docker = False
                data[6] = self.tick_data
            if data[0] is not None:
                # new cpu data
                # update the cpu text display
                self.get_widget_by_id("main_cpu").update(f"       CPU: {data[0]['overall_percent']}%    Freq: {data[0]['freq']}")
                self.get_widget_by_id("per_core").update("       " + "".join(f"Core {num}: {freq}% " for num, freq in enumerate(data[0]['per_core_percent'])))
            if data[1] is not None:
                # new mem data
                # update the memory display
                self.get_widget_by_id("memory").update(f"       Memory: {bytes2human(data[1]['total_in_use'])} / {bytes2human(data[1]['total_physical'])}    Swap: {bytes2human(data[1]['swap_used'])} / {bytes2human(data[1]['swap_total'])}")
            if data[2] is not None:
                # new disks data
                # get the table
                table = self.get_widget_by_id("disks")
                # didnt bother to optimize this :)
                # number of disks should never really be changing, if it is theres a problem LMAO
                if len(table.rows) > len(data[2]):
                    table.clear()
                if len(table.rows) < len(data[2]):
                    for disk in data[2]:
                        # add disks
                        table.add_row("", disk["name"], disk["dread_bytes"], disk["dwritten_bytes"], key=disk["name"])
                else:
                    # update disk data
                    for i, disk in enumerate(data[2]):
                        # name, dread_bytes, dwritten_bytes
                        table.update_cell(disk["name"], "read", bytes2human(disk["dread_bytes"]) + ("b/s" if disk["dread_bytes"] >= 1024 else "/s"))
                        table.update_cell(disk["name"], "written", bytes2human(disk["dwritten_bytes"]) + ("b/s" if disk["dwritten_bytes"] >= 1024 else "/s"))
                # sort because im fancy
                table.sort("read", reverse=True)
            if data[3] is not None:
                # new nics data
                table = self.get_widget_by_id("network")
                # didnt bother optimizing this either because im laazyyy, maybe soon
                if len(table.rows) != len(data[3]):
                    table.clear()
                    for nic in data[3]:
                        # add nics
                        table.add_row(nic["name"], nic["delta_sent"], nic["delta_received"], key=nic["name"])
                else:
                    # update nics data
                    for i, nic in enumerate(data[3]):
                        # name, dread_bytes, dwritten_bytes
                        # oooo fancy formatting
                        table.update_cell(nic["name"], "sent", bytes2human(nic["delta_sent"]) + ("b/s" if nic["delta_sent"] > 1024 else "/s"))
                        table.update_cell(nic["name"], "received", bytes2human(nic["delta_received"]) + ("b/s" if nic["delta_received"] > 1024 else "/s"))
                # sort by usage data
                table.sort("received", reverse=True)
            if data[4] is not None:
                # new connections data
                # get table
                table = self.get_widget_by_id("connections")
                if len(table.rows) == 0 and len(data[4]) > 0:
                    debug_send_msg(f"creating {len(data[4])} active connection rows")
                    # store keys for optimizations
                    keys = []
                    for conn in data[4]:
                        # this is basically guaranteed to be unique
                        # plus duplicates are unfancy and im very fancy
                        key = conn["name"] + conn["remote_addr"] + str(conn["pid"])
                        if key not in keys:
                            # add the row with the key and filler column
                            table.add_row("", conn["name"], conn["remote_addr"], conn["status"], conn["pid"], key=key)
                            keys.append(key)
                    # debugging because i was having struggles with this optimization stuff
                    debug_send_msg(f"created {len(keys)} active connection rows with keys={keys}")
                    # hold on to keys
                    self.connections_keys = keys
                    # update this for better update logic
                    self.last_connections = data[4]
                else:
                    # changed will contain new connections and connections
                    # that were not in the most recent payload
                    changed = diff(self.last_connections, data[4])
                    # for each changed connection
                    for conn in changed:
                        # compute the key
                        key = conn["name"] + conn["remote_addr"] + str(conn["pid"])
                        try:
                            # if this connection is in the new data and not
                            # in the old data, it must be new
                            if conn in data[4]:
                                # check for duplicates
                                if key not in self.connections_keys:
                                    # if the row doesnt already exist, create it
                                    debug_send_msg(f"new key {key}")
                                    table.add_row("", conn["name"], conn["remote_addr"], conn["status"], conn["pid"], key=key)
                                    self.connections_keys.append(key)
                            # if the key already exists, it must be a duplicate
                            # i think
                            # i hope
                            # lmao
                            elif key in self.connections_keys:
                                debug_send_msg(f"removing row from connections with key {key}")
                                # remove the row and update the connections_keys tracker
                                table.remove_row(key)
                                self.connections_keys.remove(key)
                        # this should never happen
                        except CellDoesNotExist:
                            debug_send_msg(f"row did not exist, creating row with pid {conn['pid']}")
                            # but if it does, make a new row
                            table.add_row("", conn["name"], conn["remote_addr"], conn["status"], conn["pid"],
                                          key=key)
                            self.connections_keys.append(key)
                    # update this
                    self.last_connections = data[4]
                # sort so that everything with a non-null address is at the top which looks cooler
                table.sort("address", reverse=True)
            if data[5] is not None:
                # new docker data
                # get table
                table = self.get_widget_by_id("docker")
                # if there are no rows currently and we have containers
                # can happen one of two ways:
                # 1 - first run of the program
                # 2 - server was running zero containers then started one
                if len(table.rows) == 0 and len(data[5]) > 0:
                    debug_send_msg(f"creating {len(data[5])} container rows")
                    for container in data[5]:
                        # create a row for each container with its unique key
                        table.add_row(container["container_name"], container["image_name"], container["status"], key=container["container_name"] + container["image_name"])
                    # update last_docker for optimization stuff
                    self.last_docker = data[5]
                else:
                    # get whats different
                    # should contain either
                    # containers that were stopped
                    # or containers that were just started
                    changed = diff(self.last_docker, data[5])
                    # debug_send_msg(f"num changed containers = {len(changed)}")
                    # debug_send_msg(f"changed containers = {changed}, data[5] = {data[5]}, last_docker = {self.last_docker}")
                    for container in changed:
                        # compute the key
                        key = container["container_name"] + container["image_name"]
                        try:
                            if container in data[5]:
                                # name, dread_bytes, dwritten_bytes
                                # update the cell if its changed
                                table.update_cell(key, "name", container["container_name"])
                                table.update_cell(key, "image", container["image_name"])
                                table.update_cell(key, "status", container["status"])
                            else:
                                # debug_send_msg(f"removing container{container['container_name']} from row")
                                # if its been removed/stopped, remove it from the table
                                table.remove_row(key)
                        except CellDoesNotExist:
                            # should never happen but \_(._.)_/ edge case coverage
                                # debug_send_msg(f"container row did not exist, creating row for container {container['container_name']}")
                                table.add_row(container["container_name"], container["image_name"], container["status"], key=container["container_name"] + container["image_name"])
                        except RowDoesNotExist:
                            # should never happen but \_(._.)_/ edge case coverage
                            # debug_send_msg(f"container row did not exist, creating row for container {container['container_name']}")
                            table.add_row(container["container_name"], container["image_name"], container["status"], key=container["container_name"] + container["image_name"])
                    self.last_docker = data[5]
            # tick timing :)
            # optimizing the active connections and docker containers tables
            # sped this tick time up by 4x
            # 240ms -> 62ms on a pi zero w
            t2 = time.time()
            self.get_widget_by_id("tick_time").update(f"       Tick time: {round((t2 - t1) * 1000)}ms      Server Tick Time: {data[6]}ms")
        except Exception as e:
            # if something goes wrong we catch it :)
            # hopefully
            print(f"HELP ME AH CRASHED: {e}")
            # update this so that we can skip updating the ui for an hour if something goes wrong
            # so that we're not constantly calling broken things and crashing
            # too much at least
            self._last_update_ui_crash = time.time()
            debug_send_msg(f"CRASHED WITH MESSAGE: {str(e)} of type {str(type(e))} in update_ui!")
            # use this so that i can ssh into the pi and see if anythings wrong
            with open(dt.now().isoformat().replace(":", "-") + ".txt", "w") as file:
                file.write("CRASHED WITH MESSAGE: " + str(e) + ", error type: " + str(type(e)))
            # send a text if necessary
            if not OFFLINE_MODE:
                if (time.time() - self._last_message_sent) > 3600:
                    print("sending msg")
                    self.text_handler.send_message("-----", f"update_ui crashed with error message: {str(e)}")
                    self._last_message_sent = time.time()
        # print("end of update_ui")

    def handle_bytesize_check(self):
        """
        Helper function to determine how many bytes to receive from the server
        :return: an integer number >0 of how many bytes to receive
        """
        # a little failsafe never hurt anyone
        if self.active_connection is None:
            print("active connection is none you dumbass")
            return -1
        # variables my beloved
        result = 0
        size = -1
        msg = -1
        # scuffed because im bad at programming
        bypass_initial_read = False
        # loop until success
        while result != ack_code:
            # TODO: this could be better but \_(._.)_/ im lazy
            if bypass_initial_read:
                # shhhh i know this is scuffed
                size = result
                bypass_initial_read = False
            else:
                try:
                    # wait for a four byte size from the server
                    msg = recv_exact(self.active_connection, 4)  # 2
                except ConnectionResetError:
                    # if we disconnect, so be it
                    self.active_connection = None
                    return -1
            # if the connection has been lost, break
            if not msg:
                self.active_connection = None
                return -1
            # if msg is ack (0x00)
            # yes server could want to send zero bytes but that shouldnt be the case
            # shouldnt
            # hopefully
            if msg == ack_code:
                # we're good
                return int.from_bytes(size, byteorder="big")
            else:
                # otherwise, must be the size
                size = msg
            # check the size by sending
            res = self.active_connection.sendall(msg)  # 3
            # if we're disconnected
            if res:
                # break
                self.active_connection = None
                return -1
            # receive the size or ack code back
            result = recv_exact(self.active_connection, 4)
            # scuffed but it works shh
            if result != ack_code:
                bypass_initial_read = True

        # decode it
        return int.from_bytes(size, byteorder="big")

    def parse_chunk(self, chunk: bytes):
        """
        Decodes a chunk of data from the server
        :param chunk: a chunk of bytes sent by the server
        :return: (code, parsed_data)
        """
        # edge case hopefully never called
        if len(chunk) == 0:
            return None, "Invalid data"
        # this should be self explanatory hopefully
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
            # TODO: is this try/except necessary
            try:
                return 7, unpack_int(chunk[1:17])
            except IndexError:
                return 7, None
        return None, "Invalid data"

    def handle_connection(self):
        """
        Thread-safe function for handling a connection with the server
        :return: This function returns when the server disconnects
        """
        # a little failsafe never hurt anyone
        if self.active_connection is None:
            print("active connection is none you dumbass")
            return -1
        # loop until disconnect
        while True:
            # determine how many bytes to receive
            sizeof_data_to_recv = self.handle_bytesize_check()
            # if there isnt any data, we must have disconnected
            if sizeof_data_to_recv == -1:
                print("server vanished, goodbye")
                debug_send_msg("server disconnected")
                self.active_connection = None
                break
            # receive exactly sizeof_data_to_recv bytes
            data = recv_exact(self.active_connection, sizeof_data_to_recv)
            # parse said data
            code, parsed = self.parse_chunk(data)
            # send the ack code
            self.active_connection.sendall(ack_code)
            # if there is no data (usually means invalid chunk)
            if parsed is None:
                # send a message if applicable
                if not OFFLINE_MODE and self._last_handleconn_message_sent + 3600 < time.time():
                    debug_send_msg(f"handle_connection was unable to parse data for some reason, raw={data}")
                    self.text_handler.send_message("-----", f"handle_connection was unable to parse data. code={code}, raw={data}, decoded={data.decode()}")
                    self._last_handleconn_message_sent = time.time()
                # skip to next loop iter
                continue
            # thread safety yaay
            if code == 0x1:
                with self.lock:
                    # debug_send_msg("new cpu data")
                    self.new_cpu = True
                    self.cpu_data = parsed
            elif code == 0x2:
                with self.lock:
                    # debug_send_msg("new memory data")
                    self.new_mem = True
                    self.mem_data = parsed
            elif code == 0x3:
                with self.lock:
                    # debug_send_msg("new disks data")
                    self.new_disks = True
                    self.disks_data = parsed
            elif code == 0x4:
                with self.lock:
                    # debug_send_msg("new nics data")
                    self.new_nics = True
                    self.nic_data = parsed
            elif code == 0x5:
                with self.lock:
                    # debug_send_msg("new connections data")
                    self.new_connections = True
                    self.connections_data = parsed
            elif code == 0x6:
                with self.lock:
                    # debug_send_msg("new docker data")
                    self.new_docker = True
                    self.docker_data = parsed
            elif code == 0x7:
                with self.lock:
                    self.tick_data = parsed

    def handle_server_conn_stuff(self):
        """
        Thread-safe function to handle listening for and connecting to the server, then passed off to self.handle_connection()
        """
        while True:
            try:
                # debugging yay
                debug_send_msg(f"listening on {self._host}:{self._port}")
                print(f"listening on {self._host}:{self._port}")
                # wait for a connection
                connection, address = None, None
                while connection is None and address is None:
                    connection, address = self.sock.accept()
                # now that we have a connection
                with connection:
                    # debug stuff
                    debug_send_msg(f"connected to from {address}!")
                    print(f"connected to from {address}")
                    # receive the password
                    # yes this can break if server sends a too short password
                    data = recv_exact(connection, len(self._passwd))
                    # if we're disconnected, try again later
                    if not data:
                        break
                    # if its not the password
                    if data != self._passwd:
                        # kill everyone
                        connection.sendall(wrong_pw)
                        print(f"client sent {data} instead of the right password, what a silly goose")
                        break
                    print(f"received correct password, proceeding as ordered")
                    # let the server know they sent the right password
                    connection.sendall(correct_pw)
                    data = recv_exact(connection, 4)
                    # if the server doesnt respond with ACK, break
                    if data != ack_code:
                        print("not ack :(")
                        break
                    # send ACK back
                    res = connection.sendall(ack_code)
                    # if we've been disconnected, sadness
                    if res:
                        print("goodbye client :(")
                        break
                    # pass it off to handle_connection()
                    self.active_connection = connection
                    self.handle_connection()
                    debug_send_msg("handle_connection out, server gone, re-looping")
                    self.active_connection = None
            except KeyboardInterrupt:
                print("ctrl+c, exiting..")
                if self.active_connection is not None:
                    self.active_connection.close()
            except Exception as e:
                # uncaught error elsewhere, might as well document it
                print("ERROR:", e)
                with open(dt.now().isoformat().replace(":", "-") + " - handle_server_conn_stuff.txt", "w") as file:
                    file.write("CRASHED WITH MESSAGE: " + str(e) + ", error type: " + str(type(e)))
                # send message if we're not in offline mode
                if not OFFLINE_MODE:
                    if (time.time() - self._last_message_sent) > 3600:
                        debug_send_msg("sending text due to crash: " + str(e))
                        self.text_handler.send_message("---", f"HELP ME AH CRASHED: {str(e)}")
                        self._last_message_sent = time.time()
                # wait an hour so its not too broken
                print("waiting...")
                time.sleep(3600)
                # for i in range(3600):
                #     print("w..a..i..t..i..n..g")
                #     time.sleep(1)
                print("AGAIN!")

try:
    # yeah this is stupid
    # am i gonna fix it?
    # no
    if TEST_MODE:
        client = Client(socket.gethostbyname("localhost"), 65469, b"passwd")
        client.run()
    else:
        client = Client(socket.gethostbyname("192.168.0.169"), 65469, b"passwd")
        client.run()
except KeyboardInterrupt:
    # peace
    print("ctrl+c, exiting..")
