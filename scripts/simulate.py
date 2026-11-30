"""Fake ESP32: publishes status and 1 Hz telemetry to the local MQTT broker.

uv add --dev paho-mqtt
uv run python scripts/simulate.py -u sim -p secret               # one batch, then exit
uv run python scripts/simulate.py -u sim -p secret --batches 3   # three batches
uv run python scripts/simulate.py -u sim -p secret --batches 0   # forever
uv run python scripts/simulate.py --speed 20                     # 20x faster
"""

import argparse
import json
import math
import random
import time

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

p = argparse.ArgumentParser()
p.add_argument("--host", default="localhost")
p.add_argument("--port", type=int, default=1883)
p.add_argument("-u", "--username")
p.add_argument("-p", "--password")
p.add_argument("--speed", type=float, default=1.0, help="time multiplier")
p.add_argument(
    "--batches", type=int, default=1, help="number of batches to run (0 = forever)"
)
args = p.parse_args()

AMBIENT = 28.0  # workshop ambient, degrees C
VOLTAGE = 230.0  # heater current (A) -> power (kW)
IDLE_S, DONE_S = 10, 10
STATUS_EVERY_S = 3  # repeat status, real seconds

client = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="bloca-esp32-sim")
if args.username:
    client.username_pw_set(args.username, args.password)
client.connect(args.host, args.port)
client.loop_start()

status = "idle"
last_status_at = 0.0


def publish_status(new=None):
    global status, last_status_at
    if new is not None:
        status = new
    client.publish("bloca/status", json.dumps({"status": status}), qos=1)
    last_status_at = time.monotonic()
    print("status:", status)


def tick():
    """Sleep one simulated second; repeat the status if it's due."""
    time.sleep(1 / args.speed)
    if time.monotonic() - last_status_at >= STATUS_EVERY_S:
        publish_status()


def send(seq, phase, t, temp, kw, mpa, cm):
    client.publish(
        "bloca/telemetry",
        json.dumps(
            {
                "seq": seq,
                "phase": phase,
                "phase_elapsed_s": t,
                "temp_c": round(temp, 2),
                "power_kw": round(max(kw, 0), 3),
                "pressure_mpa": round(max(mpa, 0), 4),
                "height_cm": round(cm, 2),
            }
        ),
        qos=1,
    )
    print(f"{seq:5d} {phase:11s} {temp:6.1f}C {kw:.2f}kW {mpa:.3f}MPa {cm:.1f}cm")


def run_batch():
    """Same formulas as generate_mock_telemetry.py, stepped one second at a time."""
    u, g = random.uniform, random.gauss

    # per-batch parameters
    target = u(120, 180)
    heat_tau, heat_s = u(220, 420), int(u(600, 1500))
    peak_p = u(0.15, 0.6)
    raw_h, final_h = u(90, 140), u(50, 60)  # mm
    comp_s = int(u(20, 60))
    cool_tau, cool_s = u(180, 360), int(u(480, 1200))
    amps = u(2.5, 7.5)

    def out(seq, phase, t, temp, current, pressure, height_mm):
        send(
            seq,
            phase,
            t,
            temp,
            max(current, 0) * VOLTAGE / 1000,
            max(pressure, 0),
            height_mm / 10,
        )
        tick()

    seq = 0
    temp = AMBIENT  # so the type checker knows it's set even if a phase has 0 steps

    for t in range(heat_s):
        temp = (
            AMBIENT
            + (target - AMBIENT) * (1 - math.exp(-t / heat_tau))
            + 0.6 * math.sin(t / 15)
            + g(0, 0.35)
        )
        out(
            seq,
            "heating",
            t,
            temp,
            amps + 0.3 * math.sin(t / 4) + g(0, 0.15),
            g(0.01, 0.005),
            raw_h + g(0, 0.4),
        )
        seq += 1
    temp_at_comp = temp

    for t in range(comp_s):
        f = t / max(comp_s - 1, 1)
        temp = temp_at_comp - 3.5 * f + g(0, 0.3)
        out(
            seq,
            "compression",
            t,
            temp,
            amps * max(1 - 1.4 * f, 0) + g(0, 0.1),
            peak_p * (1 - (1 - f) ** 3) + g(0, peak_p * 0.03),
            raw_h - (raw_h - final_h) * (1 - (1 - f) ** 2) + g(0, 0.3),
        )
        seq += 1
    temp_at_cool = temp

    for t in range(cool_s):
        temp = AMBIENT + (temp_at_cool - AMBIENT) * math.exp(-t / cool_tau) + g(0, 0.3)
        out(
            seq, "cooling", t, temp, g(0.1, 0.08), g(0.005, 0.004), final_h + g(0, 0.15)
        )
        seq += 1


try:
    n = 0
    while args.batches == 0 or n < args.batches:
        publish_status("idle")
        for _ in range(IDLE_S):
            tick()
        publish_status("running")
        run_batch()
        publish_status("done")
        for _ in range(DONE_S):
            tick()
        n += 1
    print("simulation finished")
except KeyboardInterrupt:
    pass
finally:
    time.sleep(0.5)  # let the last qos=1 publish flush
    client.loop_stop()
    client.disconnect()
