import docker
import psutil
import socket
import time

# flag for a few things
# mainly which address to use and how long to delay between sending messages
TEST_MODE = True

# standard stuff yay
ack_code = 0
ack_code = ack_code.to_bytes(4, "big")
correct_pw_code = 1
correct_pw_code = correct_pw_code.to_bytes(4, "big")
wrong_pw_code = 2
wrong_pw_code = wrong_pw_code.to_bytes(4, "big")

def dedup_connections(data: list):
    """
    helper function to remove most duplicates in the connections list
    :param data: list of connections, each item is another list with four items
    :return: a deduplicated list of connections
    """
    seen = set()
    deduped = []
    # for each item in the list
    for item in data:
        # unique key
        # or not, lmao
        key = (
            item[0],
            item[1],
            item[2],
            item[3]
        )
        # if we havent seen this key already
        if key not in seen:
            # we've now seen it
            seen.add(key)
            # add it to the dedup'd list
            deduped.append(item)
    # return the list
    return deduped

def recv_exact(sock, size):
    """
    Helper function for receiving exactly {size} bytes
    :param sock: connection to listen on
    :param size: amount of data to receive
    :return: a bytes() object {size} long or None if connection was dropped
    """
    data = bytearray()
    while len(data) < size:
        # print(f"waiting for {size - len(data)} bytes")
        chunk = sock.recv(size - len(data))
        if not chunk:
            print("Connection closed")
            return None
        data.extend(chunk)
    return bytes(data)

separator = b"\x00\x00"

def pack_int(value, size):
    return value.to_bytes(size, byteorder="big")

def unpack_int(b):
    return int.from_bytes(b, byteorder="big", signed=False)

def pack_string(value: str, size):
    data = value.lower().strip().encode("utf-8")
    if len(data) > size:
        data = data[:size]
    if len(data) < size:
        data += b"\x00" * (size - len(data))
    return data

def unpack_string(b: bytes):
    return b.decode().rstrip("\x00")

def make_chunk_from_data(tag, data):
    if not 0 <= tag <= 255:
        raise ValueError("Tag must fit in one byte")

    return bytes([tag]) + data + separator

# TODO: make processing slightly faster by using lists instead of dicts to save on hashing?
def pack_cpu_data(cpu_dict):
    """
    packages cpu data into a string of bytes
    :param cpu_dict: dict with keys [overall_percent, per_core_percent, freq]
    :return: string of bytes
    """
    msg = bytearray()

    msg += pack_int(0x01, 1)

    msg += pack_int(round(cpu_dict["overall_percent"]), 8)
    msg += pack_int(len(cpu_dict["per_core_percent"]), 2)

    per_core_usage = bytearray()
    # print(type(round(cpu_dict["per_core_percent"][0])))
    # print(type(pack_int(round(cpu_dict["per_core_percent"][0]), 8)))
    # per_core_usage.extend([pack_int(round(x), 8) for x in cpu_dict["per_core_percent"]])
    for core_percent in cpu_dict["per_core_percent"]:
        per_core_usage += pack_int(round(core_percent), 8)
    msg += per_core_usage

    msg += pack_int(round(cpu_dict["freq"]), 16)

    msg += pack_int(0, 1)
    msg += pack_int(0, 1)
    msg += pack_int(0, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    return bytes(msg)

def pack_mem_data(mem_dict):
    """
    packages memory data into a string of bytes
    :param mem_dict: a dict of memory with keys [total_physical, total_in_use, swap_total, swap_used]
    :return: string of bytes
    """
    msg = bytearray()

    msg += pack_int(0x02, 1)

    msg += pack_int(mem_dict["total_physical"], 20)
    msg += pack_int(mem_dict["total_in_use"], 20)
    msg += pack_int(mem_dict["swap_total"], 20)
    msg += pack_int(mem_dict["swap_used"], 20)

    msg += pack_int(0, 1)
    msg += pack_int(0, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    return bytes(msg)

def pack_disks(disks_list):
    """
    packages disks data into a string of bytes
    :param disks_list: a list of dictionaries, each list item a dictionary with keys [name, total_storage, total_used_storage, dread_bytes, dwritten_bytes]
    :return:
    """
    msg = bytearray()

    msg += pack_int(0x03, 1)

    msg += make_chunk_from_data(0x01, pack_int(len(disks_list), 4))
    for i, disk in enumerate(disks_list):
        tmp_data = bytearray()

        tmp_data += pack_int(i, 4)
        tmp_data += pack_string(disk["name"], 32)
        tmp_data += pack_int(disk["total_storage"], 64)
        tmp_data += pack_int(disk["total_used_storage"], 64)
        tmp_data += pack_int(disk["dread_bytes"], 36)
        tmp_data += pack_int(disk["dwritten_bytes"], 36)

        tmp_data += pack_int(0, 1)
        tmp_data += pack_int(0, 1)
        msg += tmp_data

    msg += pack_int(0, 1)
    msg += pack_int(0, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    return bytes(msg)

def pack_nics(nics_list):
    """
    packages network cards data into a string of bytes
    :param nics_list: list of dictionaries, each with keys [name, delta_sent, delta_received]
    :return:
    """
    msg = bytearray()

    msg += pack_int(0x04, 1)

    msg += make_chunk_from_data(0x01, pack_int(len(nics_list), 4))
    for i, nic in enumerate(nics_list):
        tmp_data = bytearray()

        tmp_data += pack_int(i, 4)
        tmp_data += pack_string(nic["name"], 64)
        tmp_data += pack_int(nic["delta_sent"], 36)
        tmp_data += pack_int(nic["delta_received"], 36)

        tmp_data += pack_int(0, 1)
        tmp_data += pack_int(0, 1)
        msg += tmp_data

    msg += pack_int(0, 1)
    msg += pack_int(0, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    return bytes(msg)

# TODO: make all of these use make_chunk_from_data
def pack_network_connections(conn_list):
    """
    packages active tcp connections into a string of bytes
    :param conn_list: a list of dictionaries, each with keys [remote_addr, status, pid, name]
    :return: a string of bytes
    """
    msg = bytearray()
    msg += pack_int(0x05, 1)
    msg += make_chunk_from_data(0x01, pack_int(len(conn_list), 12))
    for i, conn in enumerate(conn_list):
        tmp_data = bytearray()

        tmp_data += pack_int(i, 12)
        # name, raddr, conn.status, conn.pid
        tmp_data += pack_string(conn[1], 64)
        tmp_data += pack_string(conn[2], 32)
        tmp_data += pack_int(0 if conn[3] is None else conn[3], 32)
        tmp_data += pack_string(conn[0], 32)

        tmp_data += pack_int(0, 1)
        tmp_data += pack_int(0, 1)
        msg += tmp_data

    msg += pack_int(0, 1)
    msg += pack_int(0, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    return bytes(msg)

def pack_docker(container_list):
    """
    packages docker containers list into a string of bytes
    :param container_list: a list of dictionaries, each with keys [image_name, container_name, status]
    :return: a string of bytes
    """
    msg = bytearray()
    msg += pack_int(0x06, 1)
    msg += make_chunk_from_data(0x01, pack_int(len(container_list), 4))
    for i, container in enumerate(container_list):
        tmp_data = bytearray()

        tmp_data += pack_int(i, 4)
        tmp_data += pack_string(container["image_name"], 128)
        tmp_data += pack_string(container["container_name"], 128)
        tmp_data += pack_string(container["status"], 64)
        tmp_data += pack_int(0, 1)
        tmp_data += pack_int(0, 1)
        msg += tmp_data

    msg += pack_int(0, 1)
    msg += pack_int(0, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    msg += pack_int(15, 1)
    return bytes(msg)

class Server:
    def __init__(self, host, port, passwd):
        self._host = host
        self._port = port
        self._passwd = passwd
        self.docker_inst = docker.from_env()
        self._connected = False
        self.sock = None
        self.connect_to_pi()
        self._last_disk_timestamp = 0
        self._last_nic_timestamp = 0
        psutil.cpu_percent(percpu=True)
        counters = psutil.disk_io_counters(perdisk=True)
        self._last_disk_timestamp = time.time()
        self._last_disk_counters = {}
        for disk in counters:
            self._last_disk_counters[disk] = [counters[disk].write_bytes, counters[disk].read_bytes]
        self._last_nic_counters = {}
        counters = psutil.net_io_counters(pernic=True)
        self._last_nic_timestamp = time.time()
        for nic in counters:
            self._last_nic_counters[nic] = [counters[nic].bytes_sent, counters[nic].bytes_recv]
        time.sleep(1)

    def connect_to_pi(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # print("attempting to connect to monitor")
        self.sock.connect((self._host, self._port))
        # print("connected, sending password")
        self.sock.sendall(self._passwd)
        data = self.sock.recv(4)
        if data != correct_pw_code:
            print("incorrect password")
            return
        # print("correct password, continuing")
        self.sock.sendall(ack_code)
        data = self.sock.recv(4)
        # print(data)
        if data != ack_code:
            print("did not receive ack")
            return
        self._connected = True

    def get_data(self):
        """
        gets all necessary data to send
        :return: a dict of {cpu: cpu_dict, memory: mem_dict, disks: disk_dict, nics: nic_dict, connections: connection_dict, containers: container_dict}
        """
        t1 = time.time()
        # cpu
        cpu_data = {
            "overall_percent": round(psutil.cpu_percent()),
            "per_core_percent": [round(x) for x in psutil.cpu_percent(percpu=True)],
            "freq": round(psutil.cpu_freq(percpu=False).current),
        }

        # memory
        virt_mem = psutil.virtual_memory()
        swap_mem = psutil.swap_memory()
        memory_data = {
            "total_physical": virt_mem.total,
            "total_in_use": virt_mem.used,
            "swap_total": swap_mem.total,
            "swap_used": swap_mem.used
        }

        # disk
        counters = psutil.disk_io_counters(perdisk=True)
        t2 = time.time()
        disks = []
        for disk in counters:
            if "loop" not in disk.lower():
                disks.append({
                    "name": disk,
                    "total_storage": 0,
                    "total_used_storage": 0,
                    "dread_bytes": round((counters[disk].read_bytes - self._last_disk_counters[disk][1]) / (t2 - self._last_disk_timestamp)),
                    "dwritten_bytes": round((counters[disk].write_bytes - self._last_disk_counters[disk][0]) / (t2 - self._last_disk_timestamp)),
                })
            self._last_disk_counters[disk] = [counters[disk].write_bytes, counters[disk].read_bytes]
        self._last_disk_timestamp = t2

        # nics
        counters = psutil.net_io_counters(pernic=True)
        t2 = time.time()
        nics = []
        for nic in counters:
            nics.append({
                "name": nic,
                "delta_sent": round((counters[nic].bytes_sent - self._last_nic_counters[nic][0]) / (t2 - self._last_nic_timestamp)),
                "delta_received": round((counters[nic].bytes_recv - self._last_nic_counters[nic][1]) / (t2 - self._last_nic_timestamp)),
            })
            self._last_nic_counters[nic] = [counters[nic].bytes_sent, counters[nic].bytes_recv]
        self._last_nic_timestamp = t2

        # connections
        connections = []
        proc_names = {}
        for p in psutil.process_iter(['pid', 'name']):
            proc_names[p.pid] = p.name()
        for conn in psutil.net_connections(kind='inet'):
            raddr = ""
            if conn.raddr:
                raddr = f"{conn.raddr[0]}:{conn.raddr[1]}"
            name = proc_names.get(conn.pid, '?') or ''
            connections.append([name, raddr, conn.status, conn.pid])
        connections = dedup_connections(connections)

        containers = []
        # image_name container_name status
        for container in self.docker_inst.containers.list():
            tmp = container.health
            img = str(container.image)
            containers.append({
                "container_name": container.name,
                "image_name": img[img.find("'") + 1:img.rfind("'")],
                "status": container.status + ("" if tmp == "unknown" else " " + tmp),
            })
        return {
            "cpu": cpu_data,
            "memory": memory_data,
            "disks": disks,
            "nics": nics,
            "connections": connections,
            "containers": containers,
            "tick_time": time.time() - t1
        }

    def handle_bytesize_check(self, size: int, timeout=3):
        if size == 0:
            return False
        size = size.to_bytes(4, "big")
        valid = False
        tries = 0
        while not valid and tries < timeout:
            # print(f"sending: {int.from_bytes(size, byteorder="big")}")
            self.sock.sendall(size)
            # print("listening..")
            result = recv_exact(self.sock, 4)
            # print(f"received: {int.from_bytes(result, byteorder="big")}, matches={result == size}")
            valid = result == size
            if valid:
                # print("result matched, sending ack")
                self.sock.sendall(ack_code)
                # print("handle bytesize out2")
                return valid
            else:
                # print("result did not match, sending no ack")
                self.sock.sendall(wrong_pw_code)
                tries += 1
        if not valid:
            print("tried three times, no match :( sad")
        # print("handle bytesize out")
        return valid

    def send_message(self, msg_bytes: bytes, num_retries=3):
        success = self.handle_bytesize_check(len(msg_bytes))
        if not success:
            print("failure :(")
            return False
        success = False
        tries = 0
        while not success and tries < num_retries:
            # print("sending data")
            self.sock.sendall(msg_bytes)
            # print("waiting on receiving..")
            data = recv_exact(self.sock, 4)
            # print(f"received {int.from_bytes(data, byteorder="big")}")
            success = data == ack_code
            tries += 1
        return success

    def run(self):
        try:
            # for i in range(10):
            while True:
                # print("getting data..")
                data = self.get_data()
                # print("got data")
                # {cpu: cpu_dict, memory: mem_dict, disks: disk_dict, nics: nic_dict, connections: connection_dict, containers: container_dict}
                cpu_bytes = pack_cpu_data(data["cpu"])
                mem_bytes = pack_mem_data(data["memory"])
                disk_bytes = pack_disks(data["disks"])
                nic_bytes = pack_nics(data["nics"])
                conn_bytes = pack_network_connections(data["connections"])
                containers_bytes = pack_docker(data["containers"])
                tick_time_bytes = make_chunk_from_data(0x7, pack_int(round(data["tick_time"] * 1000), 16))
                self.send_message(cpu_bytes)
                self.send_message(mem_bytes)
                self.send_message(disk_bytes)
                self.send_message(nic_bytes)
                self.send_message(conn_bytes)
                self.send_message(containers_bytes)
                # print(f"sending: {tick_time_bytes}")
                self.send_message(tick_time_bytes)
                # print("sent")
                time.sleep(1 if TEST_MODE else 10)
        except ConnectionResetError:
            while not self._connected:
                try:
                    self.connect_to_pi()
                except:
                    time.sleep(300)
        except KeyboardInterrupt:
            if self.sock is not None:
                self.sock.close()

# def print_dict(dictionary, pre=""):
#   for k, v in dictionary.items():
#     if type(v) == dict:
#       print(pre + k + ": ")
#       print_dict(v, pre=pre + "    ")
#     elif type(v) == list:
#       print(pre + k + ": [")
#       for item in v:
#         if type(item) == dict:
#           print(pre + "{")
#           print_dict(item, pre=pre + "    ")
#           print(pre + "},")
#         else:
#           print(pre + "    " + str(item) + ",")
#       print(pre + "]")
#     else:
#       print(pre + k + ": " + str(v))

if TEST_MODE:
    server = Server(socket.gethostbyname("localhost"), 65469, b"passwd")
    server.run()
else:
    # print("starting server on localhost attempting to connect to 192.168.0.169:65469")
    server = Server(socket.gethostbyname("192.168.0.169"), 65469, b"passwd")
    server.run()

# print("docker container test 1")
# c = [
#     {
#         "image_name": "pihole/pihole:latest",
#         "container_name": "pihole",
#         "status": "Up 20 hours (unhealthy)",
#     },
#     {
#         "image_name": "registry.gitlab.com/crafty-controller/crafty-4:latest",
#         "container_name": "crafty_container",
#         "status": "Up 24 hours",
#     },
#     {
#         "image_name": "ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0",
#         "container_name": "immich_postgres",
#         "status": "Up 24 hours (healthy)",
#     },
#     {
#         "image_name": "actualbudget/actual-server:latest",
#         "container_name": "my_budget",
#         "status": "Up 24 hours",
#     }
# ]
# bytes_ = pack_docker(c)
# # print("raw:", str(bytes_)[2:-2].replace("\\x", " ").strip())
# # print("decoded:", bytes_.decode("utf-8"))
# print("-------")
# print(unpack_docker_bytes(bytes_))
# print("\n-----------\n")
#
# print("network connections test 1")
# n = [
#     {
#         "remote_addr": "192.168.0.91:60349 ",
#         "status": "ESTABLISHED",
#         "pid": 455361,
#         "name": "sshd-session"
#     },
#     {
#         "remote_addr": "127.0.0.1:25566",
#         "status": "TIME_WAIT",
#         "pid": 0,
#         "name": "?"
#     },
#     {
#         "remote_addr": "-",
#         "status": "NONE",
#         "pid": 77955,
#         "name": "zerotier-one"
#     }
# ]
#
# bytes_ = pack_network_connections(n)
# # print("raw:", str(bytes_)[2:-2].replace("\\x", " ").strip())
# # print("decoded:", bytes_.decode("utf-8"))
# print("-------")
# print(unpack_connections_bytes(bytes_))
# print("\n-----------\n")
#
# print("network interface cards test 1")
# nics = [
#     {
#         "name": "WiFi 2",
#         "delta_sent": 6144,
#         "delta_received": 19922944,
#     },
#     {
#         "name": "Ethernet 2",
#         "delta_sent": 12,
#         "delta_received": 1,
#     },
#     {
#         "name": "Local Area Connection* 11",
#         "delta_sent": 2,
#         "delta_received": 2,
#     },
#     {
#         "name": "ZeroTier One [-----]",
#         "delta_sent": 24886,
#         "delta_received": 14,
#     }
# ]
# bytes_ = pack_nics(nics)
#
# # print("raw:", str(bytes_)[2:-2].replace("\\x", " ").strip())
# # print("decoded:", bytes_.decode("utf-8"))
# print("-------")
# # print(nics)
# print(unpack_nic_bytes(bytes_))
# print("\n-----------\n")
#
# # print("disks test 1")
# #

# disks = [
#     {
#         "name": "PhysicalDrive0",
#         "total_storage": 997964328960,
#         "total_used_storage": 688944840704,
#         "dread_bytes": 314572800,
#         "dwritten_bytes": 214572800
#     },
#     {
#         "name": "PhysicalDrive1",
#         "total_storage": 1000000,
#         "total_used_storage": 70000000,
#         "dread_bytes": 135168,
#         "dwritten_bytes": 103936
#     },
#     {
#         "name": "PhysicalDrive2",
#         "total_storage": 500000000,
#         "total_used_storage": 49,
#         "dread_bytes": 314572800,
#         "dwritten_bytes": 214572800
#     }
# ]
# bytes_ = pack_disks(disks)

# print("raw:", str(bytes_)[2:-2].replace("\\x", " ").strip())
# # print("decoded:", bytes_.decode("utf-8"))
# print("-------")
# print(disks)
# print(unpack_disks_bytes(bytes_))
# print("\n-----------\n")
# #
# print("memory test 1")
# memory = {
#         "total_physical": 16 * 1024 * 1024 * 1024,
#         "total_in_use": round((15.9 - 9.7) * 1024 * 1024 * 1024),
#         "swap_total": 9663676416,
#         "swap_used": 1003532288
#     }
# bytes_ = pack_mem_data(memory)
#
# # print("raw:", str(bytes_)[2:-2].replace("\\x", " ").strip())
# # print("decoded:", bytes_.decode("utf-8"))
# print("-------")
# print(memory)
# print(unpack_memory_bytes(bytes_))
# print("\n-----------\n")
#
# print("cpu test 1")
# # overall_percent, per_core_percent, logical_cores, freq
# cpu_percents = [18.4, 16.5, 1.4, 1.5, 17.3, 18.3, 0.5, 0.5, 6.1, 5.9, 3.2, 3.0]
# cpu = {
#     "overall_percent": round(87.5),
#     "per_core_percent": cpu_percents,
#     "freq": 3701
# }
# bytes_ = pack_cpu_data(cpu)
#
# # print("raw:", str(bytes_)[2:-2].replace("\\x", " ").strip())
# # print("decoded:", bytes_.decode("utf-8"))
# print("-------")
# print(cpu)
# print(unpack_cpu_bytes(bytes_))
# print("\n-----------\n")