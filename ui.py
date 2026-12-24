from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.coordinate import Coordinate
from textual.widgets import DataTable, Label
from psutil._common import bytes2human

cpu_data = {'overall_percent': 2, 'logical_cores': 8, 'per_core_percent': [1, 0, 2, 1, 1, 0, 0, 5], 'freq': 917}
mem_data = {'total_physical': 16127561728, 'total_in_use': 4353421312, 'swap_total': 4294963200, 'swap_used': 0}
disks_data = [{'name': 'sda', 'total_storage': 0, 'total_used_storage': 0, 'dread_bytes': 0, 'dwritten_bytes': 0}, {'name': 'sr0', 'total_storage': 0, 'total_used_storage': 0, 'dread_bytes': 0, 'dwritten_bytes': 0}, {'name': 'sdb', 'total_storage': 0, 'total_used_storage': 0, 'dread_bytes': 0, 'dwritten_bytes': 0}, {'name': 'sdb1', 'total_storage': 0, 'total_used_storage': 0, 'dread_bytes': 0, 'dwritten_bytes': 0}, {'name': 'sdb2', 'total_storage': 0, 'total_used_storage': 0, 'dread_bytes': 0, 'dwritten_bytes': 0}, {'name': 'sdb3', 'total_storage': 0, 'total_used_storage': 0, 'dread_bytes': 0, 'dwritten_bytes': 0}, {'name': 'dm-0', 'total_storage': 0, 'total_used_storage': 0, 'dread_bytes': 0, 'dwritten_bytes': 0}]
nic_data = [{'name': 'lo', 'delta_sent': 13102, 'delta_received': 13102}, {'name': 'eno1', 'delta_sent': 3672, 'delta_received': 3840}, {'name': 'virbr1', 'delta_sent': 0, 'delta_received': 0}, {'name': 'virbr0', 'delta_sent': 0, 'delta_received': 0}, {'name': 'br-4cda0a332683', 'delta_sent': 0, 'delta_received': 0}, {'name': 'br-7d873c643d81', 'delta_sent': 0, 'delta_received': 0}, {'name': 'docker0', 'delta_sent': 0, 'delta_received': 0}, {'name': 'zttqh7omnr', 'delta_sent': 0, 'delta_received': 0}, {'name': 'vethf9855bb', 'delta_sent': 0, 'delta_received': 0}, {'name': 'veth613c520', 'delta_sent': 0, 'delta_received': 0}, {'name': 'veth4615330', 'delta_sent': 0, 'delta_received': 0}, {'name': 'veth2ba1c5f', 'delta_sent': 0, 'delta_received': 0}, {'name': 'vethb658736', 'delta_sent': 0, 'delta_received': 0}, {'name': 'veth555f7a8', 'delta_sent': 0, 'delta_received': 0}, {'name': 'vethb1582a4', 'delta_sent': 0, 'delta_received': 0}]
connections_data = [{'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 820634, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '192.168.0.91:57565', 'status': 'established', 'pid': 1044657, 'name': 'sshd-session'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 820647, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'none', 'pid': 67388, 'name': 'systemd-networkd'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 821026, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 820647, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'listen', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'none', 'pid': 820647, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'listen', 'pid': 77524, 'name': 'filezilla-server'}, {'remote_addr': '', 'status': 'none', 'pid': 819275, 'name': 'python3'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '172.66.168.209:443', 'status': 'established', 'pid': 5710, 'name': 'playitd'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 820930, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'none', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'listen', 'pid': 77573, 'name': 'miniserv.pl'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'listen', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'listen', 'pid': 820897, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'listen', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'none', 'pid': 820634, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'none', 'pid': 77575, 'name': 'chronyd'}, {'remote_addr': '', 'status': 'none', 'pid': 5710, 'name': 'playitd'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 821507, 'name': 'java'}, {'remote_addr': '', 'status': 'none', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'listen', 'pid': 820804, 'name': 'python3'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 820938, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'none', 'pid': 819275, 'name': 'python3'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 820890, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'listen', 'pid': 77524, 'name': 'filezilla-server'}, {'remote_addr': '', 'status': 'listen', 'pid': 77598, 'name': 'smbd'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 821468, 'name': 'java'}, {'remote_addr': '', 'status': 'listen', 'pid': 77524, 'name': 'filezilla-server'}, {'remote_addr': '', 'status': 'listen', 'pid': 77598, 'name': 'smbd'}, {'remote_addr': '', 'status': 'listen', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'listen', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 820771, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'listen', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'listen', 'pid': 1044656, 'name': 'sshd-session'}, {'remote_addr': '', 'status': 'listen', 'pid': 820782, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 77584, 'name': 'miniserv.pl'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 821163, 'name': 'pihole-ftl'}, {'remote_addr': '', 'status': 'none', 'pid': 820634, 'name': 'cloudflared'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 5710, 'name': 'playitd'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'none', 'pid': 5710, 'name': 'playitd'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'listen', 'pid': 820836, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'listen', 'pid': 77598, 'name': 'smbd'}, {'remote_addr': '', 'status': 'listen', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 1044656, 'name': 'sshd-session'}, {'remote_addr': '172.66.168.209:443', 'status': 'established', 'pid': 5710, 'name': 'playitd'}, {'remote_addr': '', 'status': 'listen', 'pid': 820826, 'name': 'docker-proxy'}, {'remote_addr': '192.168.0.91:57563', 'status': 'established', 'pid': 1044656, 'name': 'sshd-session'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '127.0.0.1:25566', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 820647, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'listen', 'pid': 106111, 'name': 'sshd'}, {'remote_addr': '', 'status': 'none', 'pid': 820647, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'listen', 'pid': 820804, 'name': 'python3'}, {'remote_addr': '', 'status': 'listen', 'pid': 77584, 'name': 'miniserv.pl'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'none', 'pid': 820634, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'listen', 'pid': 821020, 'name': 'docker-proxy'}, {'remote_addr': '', 'status': 'listen', 'pid': 77598, 'name': 'smbd'}, {'remote_addr': '127.0.0.1:25567', 'status': 'time_wait', 'pid': 0, 'name': '?'}, {'remote_addr': '', 'status': 'listen', 'pid': 821507, 'name': 'java'}, {'remote_addr': '', 'status': 'none', 'pid': 77575, 'name': 'chronyd'}, {'remote_addr': '192.168.0.169:65469', 'status': 'established', 'pid': 1044818, 'name': 'python3'}, {'remote_addr': '', 'status': 'listen', 'pid': 106111, 'name': 'sshd'}, {'remote_addr': '', 'status': 'none', 'pid': 77573, 'name': 'miniserv.pl'}, {'remote_addr': '', 'status': 'listen', 'pid': 819275, 'name': 'python3'}, {'remote_addr': '', 'status': 'none', 'pid': 77955, 'name': 'zerotier-one'}, {'remote_addr': '', 'status': 'listen', 'pid': 820634, 'name': 'cloudflared'}, {'remote_addr': '', 'status': 'listen', 'pid': 77584, 'name': 'miniserv.pl'}, {'remote_addr': '', 'status': 'listen', 'pid': 77524, 'name': 'filezilla-server'}, {'remote_addr': '', 'status': 'none', 'pid': 5710, 'name': 'playitd'}]
docker_data = [{'image_name': 'pihole/pihole:latest', 'container_name': 'pihole', 'status': 'running healthy'}, {'image_name': 'cloudflare/cloudflared:latest', 'container_name': 'cloudflared', 'status': 'running'}, {'image_name': 'cloudflare/cloudflared:latest', 'container_name': 'wonderful_greider', 'status': 'running'}, {'image_name': 'triliumnext/trilium:latest', 'container_name': 'trilium', 'status': 'running healthy'}, {'image_name': 'registry.gitlab.com/crafty-controller/crafty-4:latest', 'container_name': 'crafty_container', 'status': 'running'}, {'image_name': 'ghcr.io/immich-app/immich-server:v2', 'container_name': 'immich_server', 'status': 'running healthy'}, {'image_name': 'ghcr.io/immich-app/postgres@sha256:bcf63357191b76a916ae5eb93464d65c07511da41e3bf7a8416db519b40b1c23', 'container_name': 'immich_postgres', 'status': 'running healthy'}, {'image_name': 'ghcr.io/immich-app/immich-machine-learning:v2', 'container_name': 'immich_machine_learning', 'status': 'running healthy'}, {'image_name': 'valkey/valkey@sha256:3b55fbaa0cd93cf0d9d961f405e4dfcc70efe325e2d84da207a0a8e6d8fde4f9', 'container_name': 'immich_redis', 'status': 'running healthy'}, {'image_name': 'actualbudget/actual-server:latest', 'container_name': 'my_budget', 'status': 'running'}, {'image_name': 'portainer/portainer-ce:lts', 'container_name': 'portainer', 'status': 'running'}]

class UI(App):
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
    def compose(self) -> ComposeResult:
        yield Label("CPU: 0%    Freq: 0MHz", id="main_cpu")
        yield Label("Core 0: 0%", id="per_core")
        yield Label("Memory: 0.0GB / 0.0GB    Swap: 0.0GB/0.0GB", id="memory")

        with Horizontal():
            yield self.make_table("Disks", ("Disk", "Δ Read", "Δ Written"), starting_data=disks_data, fill_func=self.add_disk_rows)
            yield self.make_table("Network", ("Interface", "Δ Sent", "Δ Received"), starting_data=nic_data, fill_func=self.add_network_rows)

        with Horizontal():
            yield self.make_table("Connections", ("Name", "Remote Address", "Status", "PID"), starting_data=connections_data, fill_func=self.add_connection_rows)
            yield self.make_table("Docker", ("Container Name", "Image", "Status"), starting_data=docker_data, fill_func=self.add_container_rows)

    def make_table(self, title, columns, starting_data=None, fill_func=None):
        table = DataTable(id=title.lower())
        table.add_columns(*columns)
        table.border_title = title
        if starting_data is not None and fill_func is not None:
            fill_func(table, starting_data)
        return table

    def add_disk_rows(self, table, disks):
        for disk in disks:
            table.add_row(
                disk["name"],
                bytes2human(disk["dread_bytes"]) + ("bps" if disk["dread_bytes"] > 0 else ""),
                bytes2human(disk["dwritten_bytes"]) + ("bps" if disk["dwritten_bytes"] > 0 else ""),
            )

    def add_network_rows(self, table, cards):
        for card in cards:
            table.add_row(
                card["name"],
                bytes2human(card["delta_sent"]) + ("bps" if card["delta_sent"] > 0 else ""),
                bytes2human(card["delta_received"]) + ("bps" if card["delta_received"] > 0 else ""),
            )

    def add_connection_rows(self, table, connections):
        for conn in connections:
            table.add_row(
                conn["name"],
                conn["remote_addr"],
                conn["status"],
                str(conn["pid"]),
            )

    def add_container_rows(self, table, containers):
        for container in containers:
            table.add_row(
                container["container_name"],
                container["image_name"],
                container["status"],
            )
    # def on_mount(self) -> None:
    #     table = self.query_one(DataTable)
    #     self.table = table
    #     table.add_columns(*rows[0])
    #     for row in rows[1:]:
    #         table.add_row(*row)
    #     self.set_interval(2, self.update_table)
    #
    # def update_table(self) -> None:
    #     for i, row in enumerate(rows[1:]):
    #         coord = Coordinate(row=i, column=1)
    #         row[1] += 10
    #         self.table.update_cell_at(coord, row[1])
    #         coord = Coordinate(row=i, column=2)
    #         row[2] += 10
    #         self.table.update_cell_at(coord, row[2])

app = UI()
app.run()
