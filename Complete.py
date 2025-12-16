import subprocess
import time
from datetime import datetime
from rich.console import Console
from rich.table import Table

# Devices to monitor
devices = {
    "Router": "10.201.223.133",
    "Laptop": "10.201.223.89",
    "Myphone": "10.201.223.252",
    "Glen_phone": "10.201.223.243",
    "Kendo": "10.201.223.242"
}

# Track last known status
status_map = {name: None for name in devices}

console = Console()

def ping_details(ip):
    try:
        # Run ping for statistics
        result = subprocess.run(
            ["ping", "-c", "4", "-W", "1", ip],
            capture_output=True,
            text=True
        )

        output = result.stdout + result.stderr

        # Default values
        packet_loss = 100.0
        latency = None
        throughput = None

        # Extract packet loss
        for line in output.split("\n"):
            if "packet loss" in line:
                parts = line.split(",")
                for p in parts:
                    if "%" in p:
                        packet_loss = float(p.strip().split("%")[0])
                        break

        # Extract latency (avg)
        for line in output.split("\n"):
            if "rtt" in line or "round-trip" in line:
                stats = line.split("=")[1].split("/")
                latency = float(stats[1])      # avg latency
                break

        # Simple throughput estimation (Mbps)
        # 56 bytes per ICMP packet × 4 pings
        if latency is not None and packet_loss < 100:
            bytes_sent = 56 * 4
            seconds = latency / 1000
            throughput = (bytes_sent * 8) / seconds / 1_000_000
        else:
            throughput = 0.0

        status = "ONLINE" if packet_loss < 100 else "OFFLINE"
        return status, packet_loss, latency, throughput

    except Exception:
        return "OFFLINE", 100.0, None, 0.0


def log_event(device_name, ip, status):
    with open("netwatch_log.txt", "a") as f:
        f.write(f"[{datetime.now()}] {device_name} ({ip}) is now {status}\n")

def display_table(device_stats):
    table = Table(title="NETWATCH — Network Monitor")

    table.add_column("Device", style="cyan")
    table.add_column("IP", style="yellow")
    table.add_column("Status", style="bold")
    table.add_column("Packet Loss (%)", style="magenta")
    table.add_column("Latency (ms)", style="green")
    table.add_column("Throughput (Mbps)", style="blue")

    for name, stats in device_stats.items():
        status, loss, latency, throughput = stats
        color = "green" if status == "ONLINE" else "red"

        table.add_row(
            name,
            devices[name],
            f"[{color}]{status}[/{color}]",
            str(loss),
            str(latency),
            f"{throughput:.2f}"
        )

    console.clear()
    console.print(table)


print("Starting NetWatch...")
time.sleep(1)

device_stats = {name: ("UNKNOWN", None, None, None) for name in devices}

while True:
    for name, ip in devices.items():
        status, loss, latency, throughput = ping_details(ip)

        # Detect state change only (ONLINE <-> OFFLINE)
        if device_stats[name][0] != status:
            log_event(name, ip, status)

        # Update stats
        device_stats[name] = (status, loss, latency, throughput)

    display_table(device_stats)
    time.sleep(10)

