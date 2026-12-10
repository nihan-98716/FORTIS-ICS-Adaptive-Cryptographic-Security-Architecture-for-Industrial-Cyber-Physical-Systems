import asyncio
from contextlib import asynccontextmanager

# Friendly dependency check:
# Install with: python -m pip install -r requirements.txt
try:
    import serial
    import serial.tools.list_ports
except ModuleNotFoundError as exc:
    raise SystemExit(
        "Missing dependency: pyserial. "
        "Run: python -m pip install -r requirements.txt"
    ) from exc

import hashlib

import os

import re

import threading

import time

from pathlib import Path



from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from fastapi.middleware.cors import CORSMiddleware

from fastapi.responses import FileResponse



shutdown_requested = False





# ============================================================

# FORTIS-ICS

# READ-ONLY SECURITY MONITORING BACKEND

#

# Architecture:

#

# ESP32 / UNO

#      |

#      v

# STM32 Blue Pill

#      |

#      v

# TM4C123 Receiver

#      |

#      | USB serial

#      v

# Python Backend

#      |

#      | WebSocket / REST

#      v

# React Dashboard

#

# ATTACKS ARE NOT TRIGGERED FROM THE DASHBOARD.

# They are injected from the ESP32 serial monitor.

#

# Dashboard responsibilities:

#   - Receive TM4C logs

#   - Track MAIN_01 and UNO_01 independently

#   - Store encrypted packet metadata

#   - Store decrypted packet data

#   - Track security decisions

#   - Track attacks/rejections

#   - Push live state to frontend

#

# IMPORTANT:

# The backend does NOT replace the TM4C decryptor.

# The TM4C remains the actual receiver/decryption stage.

# ============================================================





# ============================================================

# CONFIGURATION

# ============================================================



TM4C_SERIAL_PORT = os.getenv("TM4C_SERIAL_PORT")

TM4C_BAUD_RATE = 115200



# Optional ESP32 serial monitor connection (READ-ONLY debug observation).

# NOTE: All authoritative telemetry for BOTH MAIN_01 and UNO_01

# is ingested exclusively from the TM4C receiver through Blue Pill.








# ============================================================
# RUNTIME GLOBALS
# ============================================================

MAX_EVENTS = 100
MAX_LOGS = 250
MAX_PACKETS_PER_NODE = 100

state_lock = threading.RLock()
websocket_clients = set()
event_loop = None
backend_started_at = time.time()

tm4c_serial = None
tm4c_serial_running = False

FRONTEND_DIST = Path(__file__).resolve().parent / "dist"

def find_tm4c_port() -> str | None:

    """

    Dynamically discover the TM4C123G LaunchPad virtual serial port.

    Matches TI Stellaris / ICDI hardware VID:PID (0x1CBE:0x00FD),

    device description, or TM4C_SERIAL_PORT environment variable.

    """

    env_port = os.getenv("TM4C_SERIAL_PORT")

    ports = list(serial.tools.list_ports.comports())



    # 1. User env override if currently present in system

    if env_port:

        for p in ports:

            if p.device.upper() == env_port.upper():

                return p.device



    # 2. Match Texas Instruments Stellaris / TM4C VID:PID (1CBE:00FD)

    for p in ports:

        if p.vid == 0x1CBE and p.pid == 0x00FD:

            return p.device



    # 3. Match known descriptors

    for p in ports:

        desc = (p.description or "").upper()

        hwid = (p.hwid or "").upper()

        if any(k in desc or k in hwid for k in ["STELLARIS", "TM4C", "ICDI"]):

            return p.device



    # 4. Fallback: If env_port was set, return it even if not enumerated yet

    if env_port:

        return env_port



    return None








def make_node_state(node_name: str):

    return {

        "node": node_name,



        "status": "OFFLINE",



        "packet_id": 0,

        "authenticated": "UNKNOWN",

        "threat": "UNKNOWN",

        "policy": "UNKNOWN",



        "algorithm": "UNKNOWN",

        "key_version": 0,

        "key_fingerprint": "",



        "gas": None,

        "gas_status": "UNKNOWN",



        "temperature": None,

        "humidity": None,



        "iv": "",

        "encrypted_data": "",

        "encrypted_frame": "",

        "decrypted_data": "",



        "crypto_status": "IDLE",

        "action": "WAITING",



        "last_attack": None,

        "last_attack_time": None,



        "packets_total": 0,

        "packets_verified": 0,

        "packets_rejected": 0,

        "attacks": 0,



        "key_rotated": False,



        "traffic": [],

        "events": [],

        "logs": [],

    }





# ============================================================

# GLOBAL DASHBOARD STATE

# ============================================================



system_state = {

    "backend": "ONLINE",



    "tm4c": "OFFLINE",

    "tm4c_port": "",

    "blue_pill": "UNKNOWN",

    "uart": "DISCONNECTED",



    "selected_node": "MAIN_01",



    "nodes": {

        "MAIN_01": make_node_state("MAIN_01"),

        "UNO_01": make_node_state("UNO_01"),

    },



    # Global activity for ALL NODES view.

    "events": [],

    "logs": [],



    "uptime_seconds": 0,



    "system_banner": "SYSTEM STARTING",

}





# ============================================================

# STATE HELPERS

# ============================================================



def now_string():

    return time.strftime("%H:%M:%S")





def node_exists(node: str):

    return node in system_state["nodes"]





def get_node(node: str):

    return system_state["nodes"].get(node)





def add_global_event(message: str, event_type: str = "info"):

    event = {

        "time": now_string(),

        "message": message,

        "type": event_type,

    }



    with state_lock:

        system_state["events"].insert(0, event)

        system_state["events"] = system_state["events"][:MAX_EVENTS]



    notify_dashboard()





def add_node_event(

    node: str,

    message: str,

    event_type: str = "info",

):

    if not node_exists(node):

        add_global_event(message, event_type)

        return



    event = {

        "time": now_string(),

        "message": message,

        "type": event_type,

    }



    with state_lock:

        node_state = system_state["nodes"][node]



        node_state["events"].insert(0, event)

        node_state["events"] = node_state["events"][:MAX_EVENTS]



        system_state["events"].insert(

            0,

            {

                "time": event["time"],

                "node": node,

                "message": message,

                "type": event_type,

            },

        )



        system_state["events"] = system_state["events"][:MAX_EVENTS]



    notify_dashboard()





def add_node_log(

    node: str,

    source: str,

    line: str,

    level: str = "info",

):

    entry = {

        "time": now_string(),

        "source": source,

        "level": level,

        "message": line,

    }



    if node_exists(node):

        with state_lock:

            node_state = system_state["nodes"][node]



            node_state["logs"].insert(0, entry)

            node_state["logs"] = node_state["logs"][:MAX_LOGS]



    with state_lock:

        global_entry = dict(entry)

        global_entry["node"] = node



        system_state["logs"].insert(0, global_entry)

        system_state["logs"] = system_state["logs"][:MAX_LOGS]



    notify_dashboard()





def add_global_log(

    source: str,

    line: str,

    level: str = "info",

):

    entry = {

        "time": now_string(),

        "source": source,

        "level": level,

        "message": line,

    }



    with state_lock:

        system_state["logs"].insert(0, entry)

        system_state["logs"] = system_state["logs"][:MAX_LOGS]



    notify_dashboard()





def notify_dashboard():

    if event_loop is None:

        return



    try:

        asyncio.run_coroutine_threadsafe(

            broadcast_state(),

            event_loop,

        )

    except Exception:

        pass





def get_state():

    """

    Frontend receives the complete state.



    The frontend can select:

      MAIN_01

      UNO_01

      ALL



    The backend deliberately keeps both nodes in memory so changing

    the dropdown does not affect serial collection.

    """



    with state_lock:

        state = {

            "backend": system_state["backend"],

            "tm4c": system_state["tm4c"],

            "tm4c_port": system_state.get("tm4c_port", ""),

            "blue_pill": system_state["blue_pill"],

            "uart": system_state["uart"],

            "selected_node": system_state["selected_node"],

            "system_banner": system_state["system_banner"],

            "uptime_seconds": round(

                time.time() - backend_started_at,

                2,

            ),



            "nodes": {},

            "events": [

                dict(event)

                for event in system_state["events"]

            ],

            "logs": [

                dict(log)

                for log in system_state["logs"]

            ],

        }



        for node_name, node_state in system_state["nodes"].items():

            copied = dict(node_state)



            copied["traffic"] = [

                dict(packet)

                for packet in node_state["traffic"]

            ]



            copied["events"] = [

                dict(event)

                for event in node_state["events"]

            ]



            copied["logs"] = [

                dict(log)

                for log in node_state["logs"]

            ]



            if copied["last_attack"] is not None:

                copied["last_attack"] = dict(

                    copied["last_attack"]

                )



            state["nodes"][node_name] = copied



        return state





async def broadcast_state():

    if not websocket_clients:

        return



    payload = get_state()

    dead = []



    for websocket in list(websocket_clients):

        try:

            await websocket.send_json(payload)

        except Exception:

            dead.append(websocket)



    for websocket in dead:

        websocket_clients.discard(websocket)





def update_node(node: str, **updates):

    if not node_exists(node):

        return



    with state_lock:

        system_state["nodes"][node].update(updates)





def upsert_traffic(node: str, packet_id: int, **updates):

    if not node_exists(node):

        return



    with state_lock:

        traffic = system_state["nodes"][node]["traffic"]



        found = None



        for packet in traffic:

            if packet["id"] == packet_id:

                found = packet

                break



        if found is None:

            found = {

                "id": packet_id,

                "received_at": time.time(),



                "node": node,



                "authenticated": "UNKNOWN",

                "threat": "UNKNOWN",

                "policy": "UNKNOWN",



                "algorithm": "UNKNOWN",

                "key_version": 0,



                "gas": None,

                "gas_status": "UNKNOWN",



                "temperature": None,

                "humidity": None,



                "iv": "",

                "encrypted_data": "",

                "encrypted_frame": "",

                "decrypted_data": "",



                "encrypted": False,

                "action": "WAITING",

            }



            traffic.insert(0, found)



        found.update(updates)



        system_state["nodes"][node]["traffic"] = (

            traffic[:MAX_PACKETS_PER_NODE]

        )





# ============================================================

# TELEMETRY PARSER

# ============================================================



def parse_plaintext_packet(packet: str):

    result = {

        "node": "UNKNOWN",

        "packet_id": 0,

        "uptime_ms": 0,



        "gas": None,

        "gas_status": "UNKNOWN",



        "temperature": None,

        "humidity": None,



        "threat_test": "UNKNOWN",

    }



    if not packet:

        return result



    # ESP32:

    # PKT,1.0,MAIN_01,\<seq>,\<uptime>,\<micros>,\<heap>,

    # GAS=1034,GAS_STATUS=NORMAL,RUNNING

    main_match = re.search(

        r"PKT,1\.0,MAIN_01,(\d+),(\d+)",

        packet,

    )



    # UNO:

    # PKT,1.0,UNO_01,SEQ=47,TEMP=29.5,HUM=79.0,...

    uno_match = re.search(

        r"PKT,1\.0,UNO_01,SEQ=(\d+)",

        packet,

    )



    if main_match:

        result["node"] = "MAIN_01"

        result["packet_id"] = int(main_match.group(1))

        result["uptime_ms"] = int(main_match.group(2))



    elif uno_match:

        result["node"] = "UNO_01"

        result["packet_id"] = int(uno_match.group(1))



    gas_match = re.search(

        r"GAS=(-?\d+)",

        packet,

    )



    gas_status_match = re.search(

        r"GAS_STATUS=([A-Z_]+)",

        packet,

    )



    temp_match = re.search(

        r"(?:TEMP|T)=(-?\d+(?:\.\d+)?)",

        packet,

    )



    hum_match = re.search(

        r"(?:HUM|H)=(-?\d+(?:\.\d+)?)",

        packet,

    )



    threat_match = re.search(

        r"THREAT_TEST=([A-Z]+)",

        packet,

    )



    if gas_match:

        result["gas"] = int(

            gas_match.group(1)

        )



    if gas_status_match:

        result["gas_status"] = (

            gas_status_match.group(1)

        )



    if temp_match:

        result["temperature"] = float(

            temp_match.group(1)

        )



    if hum_match:

        result["humidity"] = float(

            hum_match.group(1)

        )



    if threat_match:

        result["threat_test"] = (

            threat_match.group(1)

        )



    return result





# ============================================================

# ENCRYPTED FRAME PARSER

# ============================================================



def parse_pipe_encrypted_frame(line: str):

    """

    Current FORTIS-ICS transport:



    ENC|1.0|MAIN_01|SEQ=124|POLICY=LIGHTWEIGHT|

    ALG=AES-128|KEYVER=1|IV=...|DATA=...|HMAC=...

    """



    if not line.startswith("ENC|"):

        return None



    parts = line.strip().split("|")



    if len(parts) < 3:

        raise ValueError("Malformed ENC frame")



    values = {

        "VERSION": parts[1],

        "NODE": parts[2].upper(),

    }



    for field in parts[3:]:

        if "=" not in field:

            continue



        key, value = field.split("=", 1)

        values[key.upper()] = value



    required = [

        "SEQ",

        "POLICY",

        "ALG",

        "KEYVER",

        "IV",

        "DATA",

        "HMAC",

    ]



    for field in required:

        if field not in values:

            raise ValueError(

                f"Missing encrypted field: {field}"

            )



    return values





def parse_comma_encrypted_frame(line: str):

    """

    Legacy compatibility:



    ENCRYPTED,PKT=...,POLICY=...,ALG=...,KEYVER=...,

    IV=...,DATA=...

    """



    if not line.startswith("ENCRYPTED,"):

        return None



    values = {}



    for field in line.strip().split(",")[1:]:

        if "=" not in field:

            continue



        key, value = field.split("=", 1)

        values[key.upper()] = value



    required = [

        "PKT",

        "POLICY",

        "ALG",

        "KEYVER",

        "IV",

        "DATA",

    ]



    for field in required:

        if field not in values:

            raise ValueError(

                f"Missing encrypted field: {field}"

            )



    values["SEQ"] = values["PKT"]

    values["NODE"] = values.get(

        "NODE",

        "MAIN_01",

    ).upper()



    return values





# ============================================================

# TM4C SECURITY LOG PARSING

# ============================================================



def parse_tm4c_node_line(line: str):

    match = re.search(

        r"\[TM4C\]\s+NODE:\s*"

        r"(MAIN_01|UNO_01)",

        line,

        re.IGNORECASE,

    )



    if not match:

        return None



    return match.group(1).upper()





def parse_tm4c_policy_line(line: str):

    match = re.search(

        r"\[TM4C\]\s+POLICY:\s*"

        r"(LIGHTWEIGHT|NORMAL|ENHANCED|PARANOID)",

        line,

        re.IGNORECASE,

    )



    if not match:

        return None



    return match.group(1).upper()





def parse_tm4c_algorithm_line(line: str):

    match = re.search(

        r"\[TM4C\]\s+ALG:\s*"

        r"(AES[- ]?(?:128|256))",

        line,

        re.IGNORECASE,

    )



    if not match:

        return None



    algorithm = (

        match.group(1)

        .upper()

        .replace(" ", "-")

    )



    if algorithm == "AES128":

        algorithm = "AES-128"



    if algorithm == "AES256":

        algorithm = "AES-256"



    return algorithm





def parse_tm4c_key_line(line: str):

    match = re.search(

        r"\[TM4C\]\s+KEYVER:\s*(\d+)",

        line,

        re.IGNORECASE,

    )



    if not match:

        return None



    return int(match.group(1))





def parse_tm4c_plaintext_line(line: str):

    match = re.search(

        r"\[TM4C\]\s+PLAINTEXT:\s*(.*)",

        line,

        re.IGNORECASE,

    )



    if not match:

        return None



    return match.group(1).strip()





# ============================================================

# ENCRYPTED FRAME REGISTRATION

# ============================================================




def extract_encrypted_frame_from_tm4c_line(line: str):
    """
    Accepts:
      ENC|1.0|MAIN_01|...
      [TM4C] ENCRYPTED: ENC|1.0|MAIN_01|...
      ENCRYPTED,PKT=...
      [TM4C] ENCRYPTED: ENCRYPTED,PKT=...

    Returns:
      (parsed_frame, clean_frame)
    or:
      (None, None)
    """

    stripped = line.strip()

    if stripped.startswith("ENC|"):
        return parse_pipe_encrypted_frame(stripped), stripped

    if stripped.startswith("ENCRYPTED,"):
        return parse_comma_encrypted_frame(stripped), stripped

    match = re.search(
        r"(ENC\|.+)$",
        stripped,
        re.IGNORECASE,
    )

    if match:
        clean = match.group(1).strip()
        return parse_pipe_encrypted_frame(clean), clean

    match = re.search(
        r"(ENCRYPTED,.+)$",
        stripped,
        re.IGNORECASE,
    )

    if match:
        clean = match.group(1).strip()
        return parse_comma_encrypted_frame(clean), clean

    return None, None


def register_encrypted_frame(frame, raw_line: str):

    node = frame.get(

        "NODE",

        "UNKNOWN",

    ).upper()



    if not node_exists(node):

        return



    packet_id = int(frame["SEQ"])

    policy = frame["POLICY"].upper()



    algorithm = (

        frame["ALG"]

        .upper()

        .replace("AES128", "AES-128")

        .replace("AES256", "AES-256")

    )



    key_version = int(frame["KEYVER"])



    iv = frame["IV"]

    encrypted_data = frame["DATA"]



    with state_lock:

        node_state = system_state["nodes"][node]



        previous_key = node_state["key_version"]



        node_state["packet_id"] = packet_id

        node_state["policy"] = policy

        node_state["algorithm"] = algorithm

        node_state["key_version"] = key_version



        node_state["iv"] = iv

        node_state["encrypted_data"] = encrypted_data

        node_state["encrypted_frame"] = raw_line



        node_state["packets_total"] += 1



        node_state["key_rotated"] = (

            previous_key != 0

            and previous_key != key_version

        )



        node_state["status"] = "ONLINE"

        node_state["action"] = "RECEIVED"



    upsert_traffic(

        node,

        packet_id,

        policy=policy,

        algorithm=algorithm,

        key_version=key_version,

        iv=iv,

        encrypted_data=encrypted_data,

        encrypted_frame=raw_line,

        encrypted=True,

        action="RECEIVED",

    )



    add_node_log(

        node,

        "TM4C",

        raw_line,

    )



    if (

        previous_key != 0

        and previous_key != key_version

    ):

        add_node_event(

            node,

            f"KEY ROTATED   K-{key_version}",

            "command",

        )



    notify_dashboard()





# ============================================================

# TM4C ALERTS

# ============================================================



def parse_tm4c_alert(line: str):

    """

    Expected format:



    ALERT|NODE=MAIN_01|TYPE=HMAC_FAIL|THREAT=CRITICAL



    or:



    ALERT|NODE=UNO_01|TYPE=REPLAY|THREAT=CRITICAL

    """



    if not line.startswith("ALERT|"):

        return None



    fields = {}



    for field in line.split("|")[1:]:

        if "=" not in field:

            continue



        key, value = field.split("=", 1)

        fields[key.upper()] = value



    node = fields.get(

        "NODE",

        "UNKNOWN",

    ).upper()



    alert_type = fields.get(

        "TYPE",

        "SECURITY_EVENT",

    ).upper()



    threat = fields.get(

        "THREAT",

        "CRITICAL",

    ).upper()



    if not node_exists(node):

        return None



    return {

        "node": node,

        "type": alert_type,

        "threat": threat,

    }





def process_tm4c_alert(alert):

    node = alert["node"]

    alert_type = alert["type"]

    threat = alert["threat"]



    with state_lock:

        node_state = system_state["nodes"][node]



        node_state["status"] = "ONLINE"

        node_state["authenticated"] = "INVALID"

        node_state["threat"] = threat

        node_state["action"] = "REJECTED"

        node_state["crypto_status"] = "BLOCKED"



        node_state["attacks"] += 1

        node_state["packets_rejected"] += 1



        node_state["last_attack"] = {

            "node": node,

            "type": alert_type,

            "threat": threat,

            "time": now_string(),

        }



        node_state["last_attack_time"] = time.time()



    add_node_event(

        node,

        f"ATTACK | {alert_type} | "

        f"{threat} | REJECTED",

        "danger",

    )



    add_node_log(

        node,

        "TM4C",

        (

            f"SECURITY ALERT | "

            f"{alert_type} | {threat}"

        ),

        "danger",

    )



    notify_dashboard()





# ============================================================

# TM4C SECURITY LOG PROCESSOR

# ============================================================



def process_tm4c_security_line(

    line: str,

    current_node: str | None,

):

    """

    Processes the line-oriented TM4C output.



    Returns the currently active node when a NODE line is found.

    """



    node = parse_tm4c_node_line(line)



    if node:

        current_node = node



        update_node(

            node,

            status="ONLINE",

        )



        return current_node



    if current_node is None:

        return current_node



    # --------------------------------------------------------

    # POLICY

    # --------------------------------------------------------



    policy = parse_tm4c_policy_line(line)



    if policy:

        update_node(

            current_node,

            policy=policy,

            status="ONLINE",

        )



        return current_node



    # --------------------------------------------------------

    # ALGORITHM

    # --------------------------------------------------------



    algorithm = parse_tm4c_algorithm_line(line)



    if algorithm:

        update_node(

            current_node,

            algorithm=algorithm,

            status="ONLINE",

        )



        return current_node



    # --------------------------------------------------------

    # KEY VERSION

    # --------------------------------------------------------



    key_version = parse_tm4c_key_line(line)



    if key_version is not None:

        with state_lock:

            node_state = system_state["nodes"][

                current_node

            ]



            previous_key = node_state["key_version"]



            node_state["key_version"] = key_version

            node_state["key_rotated"] = (

                previous_key != 0

                and previous_key != key_version

            )



        if (

            previous_key != 0

            and previous_key != key_version

        ):

            add_node_event(

                current_node,

                f"KEY ROTATED   K-{key_version}",

                "command",

            )



        return current_node



    # --------------------------------------------------------

    # PLAINTEXT

    # --------------------------------------------------------



    plaintext = parse_tm4c_plaintext_line(line)



    if plaintext is not None:

        telemetry = parse_plaintext_packet(

            plaintext

        )



        # Prefer the node encoded in the plaintext.

        plaintext_node = telemetry["node"]



        if node_exists(plaintext_node):

            current_node = plaintext_node



        target = current_node



        if not node_exists(target):

            return current_node



        packet_id = telemetry["packet_id"]



        with state_lock:

            node_state = system_state["nodes"][

                target

            ]



            node_state["status"] = "ONLINE"

            node_state["decrypted_data"] = plaintext



            if packet_id:

                node_state["packet_id"] = packet_id



            node_state["gas"] = telemetry["gas"]

            node_state["gas_status"] = (

                telemetry["gas_status"]

            )



            node_state["temperature"] = (

                telemetry["temperature"]

            )



            node_state["humidity"] = (

                telemetry["humidity"]

            )



            if telemetry["uptime_ms"]:

                node_state["uptime_seconds"] = (

                    telemetry["uptime_ms"] / 1000.0

                )



        if packet_id:

            upsert_traffic(

                target,

                packet_id,

                node=target,

                gas=telemetry["gas"],

                gas_status=telemetry["gas_status"],

                temperature=telemetry["temperature"],

                humidity=telemetry["humidity"],

                decrypted_data=plaintext,

            )



        notify_dashboard()



        return current_node



    # --------------------------------------------------------

    # HMAC VALID

    # --------------------------------------------------------



    if "HMAC: VALID" in line.upper():

        with state_lock:

            node_state = system_state["nodes"][

                current_node

            ]



            node_state["authenticated"] = "VALID"

            node_state["packets_verified"] += 1

            node_state["crypto_status"] = (

                "AUTHENTICATED"

            )

            node_state["action"] = "ACCEPTED"

            node_state["status"] = "ONLINE"



            # A valid packet means the node is no longer

            # in an active rejected state.

            node_state["last_attack"] = (

                node_state["last_attack"]

                if node_state["last_attack"]

                else None

            )



        add_node_event(

            current_node,

            "HMAC VALID | PACKET ACCEPTED",

            "success",

        )



        return current_node



    # --------------------------------------------------------

    # HMAC INVALID

    # --------------------------------------------------------



    if "HMAC: INVALID" in line.upper():

        with state_lock:

            node_state = system_state["nodes"][

                current_node

            ]



            node_state["authenticated"] = "INVALID"

            node_state["packets_rejected"] += 1

            node_state["attacks"] += 1

            node_state["crypto_status"] = "BLOCKED"

            node_state["action"] = "REJECTED"



            node_state["last_attack"] = {

                "node": current_node,

                "type": "HMAC_FAIL",

                "threat": (

                    node_state["threat"]

                    if node_state["threat"] != "UNKNOWN"

                    else "CRITICAL"

                ),

                "time": now_string(),

            }



            node_state["last_attack_time"] = time.time()



        add_node_event(

            current_node,

            "HMAC INVALID | PACKET REJECTED",

            "danger",

        )



        return current_node



    # --------------------------------------------------------

    # DECRYPTION SUCCESS

    # --------------------------------------------------------



    if "DECRYPTION SUCCESS" in line.upper():

        with state_lock:

            node_state = system_state["nodes"][

                current_node

            ]



            node_state["crypto_status"] = (

                "DECRYPTED"

            )

            node_state["action"] = "ACCEPTED"

            node_state["status"] = "ONLINE"



        add_node_event(

            current_node,

            "DECRYPTION SUCCESS",

            "success",

        )



        return current_node



    # --------------------------------------------------------

    # DECRYPTION ERROR

    # --------------------------------------------------------



    if (

        "DECRYPTION ERROR" in line.upper()

        or "DECRYPTION FAILED" in line.upper()

    ):

        with state_lock:

            node_state = system_state["nodes"][

                current_node

            ]



            node_state["crypto_status"] = (

                "DECRYPTION ERROR"

            )

            node_state["action"] = "ERROR"



        add_node_event(

            current_node,

            "DECRYPTION ERROR",

            "error",

        )



        return current_node



    return current_node





# ============================================================

# TM4C SERIAL PROCESSING

# ============================================================



def process_tm4c_line(
    line: str,
    current_node: str | None,
):
    """
    Process one line received from the TM4C USB virtual COM port.

    Supported:
      - ENC|1.0|...
      - [TM4C] ENCRYPTED: ENC|1.0|...
      - ENCRYPTED,PKT=...
      - [TM4C] ENCRYPTED: ENCRYPTED,PKT=...
      - ALERT|NODE=...
      - [TM4C] ALERT|NODE=...
      - [TM4C] NODE/POLICY/ALG/KEYVER/PLAINTEXT/HMAC/DECRYPTION...
    """

    if not line:
        return current_node

    raw_line = line.strip()
    add_global_log("TM4C", raw_line)

    # Security alert may arrive with a TM4C prefix.
    alert_line = raw_line
    if alert_line.upper().startswith("[TM4C]"):
        alert_line = alert_line[6:].strip()
        if alert_line.upper().startswith("ALERT:"):
            alert_line = alert_line[6:].strip()

    alert = parse_tm4c_alert(alert_line)
    if alert is not None:
        process_tm4c_alert(alert)
        return alert["node"]

    # Encrypted frame. This intentionally uses the dedicated extractor
    # so both bare ENC| frames and "[TM4C] ENCRYPTED: ..." are accepted.
    try:
        frame, clean_frame = extract_encrypted_frame_from_tm4c_line(raw_line)
    except Exception as exc:
        add_global_event(
            f"Encrypted frame parse error: {exc}",
            "error",
        )
        return current_node

    if frame is not None:
        try:
            register_encrypted_frame(frame, raw_line)
            current_node = frame["NODE"]
        except Exception as exc:
            add_global_event(
                f"Encrypted frame registration error: {exc}",
                "error",
            )
        return current_node

    # Normal TM4C security/decryption log.
    if raw_line.startswith("[TM4C]"):
        with state_lock:
            system_state["tm4c"] = "ONLINE"
            system_state["blue_pill"] = "ONLINE"
            system_state["uart"] = "CONNECTED"

        current_node = process_tm4c_security_line(
            raw_line,
            current_node,
        )

        notify_dashboard()
        return current_node

    return current_node


# ============================================================
# FASTAPI APPLICATION
# ============================================================

def tm4c_serial_reader():

    """

    Authoritative receiver thread:

    Both ESP32 (MAIN_01) and Arduino (UNO_01) send packets

    through the STM32 Blue Pill to the TM4C123 decryptor.

    This thread dynamically discovers the TM4C virtual serial port

    and reads all encrypted frames, plaintext telemetry,

    and security decisions.

    """

    global tm4c_serial

    global tm4c_serial_running



    current_node = None



    while not shutdown_requested:

        port = find_tm4c_port()



        if not port:

            with state_lock:

                system_state["tm4c"] = "OFFLINE"

                system_state["tm4c_port"] = ""

                system_state["uart"] = "DISCONNECTED"

                system_state["system_banner"] = "SCANNING FOR TM4C RECEIVER..."

            notify_dashboard()

            time.sleep(2)

            continue



        try:

            tm4c_serial = serial.Serial(

                port,

                TM4C_BAUD_RATE,

                timeout=1,

            )



            tm4c_serial_running = True

            time.sleep(1)



            with state_lock:

                system_state["tm4c"] = "ONLINE"

                system_state["tm4c_port"] = port

                system_state["uart"] = "CONNECTED"

                system_state["system_banner"] = "SYSTEM SECURE"



            add_global_event(

                f"TM4C receiver connected on {port}",

                "success",

            )

            add_global_log("TM4C", f"Dynamic port locked: {port}")

            notify_dashboard()



            while tm4c_serial_running and not shutdown_requested:

                raw = tm4c_serial.readline()



                if not raw:

                    continue



                line = raw.decode(

                    "utf-8",

                    errors="ignore",

                ).strip()



                if line:

                    current_node = process_tm4c_line(

                        line,

                        current_node,

                    )



        except Exception as exc:

            with state_lock:

                system_state["tm4c"] = "OFFLINE"

                system_state["tm4c_port"] = ""

                system_state["blue_pill"] = "UNKNOWN"

                system_state["uart"] = "DISCONNECTED"

                system_state["system_banner"] = "TM4C SERIAL DISCONNECTED"



            add_global_event(

                f"TM4C serial disconnected ({port}): {exc}",

                "error",

            )

            notify_dashboard()



        finally:

            tm4c_serial_running = False



            if tm4c_serial is not None:

                try:

                    tm4c_serial.close()

                except Exception:

                    pass



            tm4c_serial = None

            notify_dashboard()



        time.sleep(2)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global event_loop
    global shutdown_requested
    global tm4c_serial_running
    global tm4c_serial

    shutdown_requested = False
    event_loop = asyncio.get_running_loop()

    with state_lock:
        system_state["backend"] = "ONLINE"
        system_state["system_banner"] = "SCANNING FOR TM4C RECEIVER..."

    add_global_event(
        "FORTIS-ICS backend started",
        "success",
    )

    # Only TM4C is opened by this backend.
    tm4c_thread = threading.Thread(
        target=tm4c_serial_reader,
        daemon=True,
        name="TM4C-Serial",
    )
    tm4c_thread.start()

    try:
        yield
    finally:
        shutdown_requested = True
        tm4c_serial_running = False

        if tm4c_serial is not None:
            try:
                tm4c_serial.close()
            except Exception:
                pass

        tm4c_serial = None

        if tm4c_thread.is_alive():
            tm4c_thread.join(timeout=2.0)




app = FastAPI(
    title="FORTIS-ICS Security Monitoring Backend",
    version="4.0.0",
    lifespan=lifespan,
    description=(
        "Read-only TM4C security monitoring backend for the "
        "FORTIS-ICS heterogeneous embedded security architecture."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "service": "FORTIS-ICS",
        "status": "ONLINE",
        "mode": "READ_ONLY",
        "source": "TM4C123 USB serial",
        "dashboard": "Use /api/state or WebSocket /ws",
    }


@app.get("/api/health")
async def api_health():
    with state_lock:
        return {
            "backend": system_state["backend"],
            "tm4c": system_state["tm4c"],
            "tm4c_port": system_state["tm4c_port"],
            "blue_pill": system_state["blue_pill"],
            "uart": system_state["uart"],
            "system_banner": system_state["system_banner"],
            "uptime_seconds": round(time.time() - backend_started_at, 2),
        }


@app.get("/api/state")
async def api_state():
    return get_state()


@app.get("/api/nodes")
async def api_nodes():
    state = get_state()
    return {
        "nodes": state["nodes"],
        "selected_node": state["selected_node"],
    }


@app.get("/api/nodes/{node}")
async def api_node(node: str):
    node = node.upper()
    if not node_exists(node):
        return {
            "error": "Unknown node",
            "available_nodes": list(system_state["nodes"].keys()),
        }

    state = get_state()
    return state["nodes"][node]


@app.get("/api/events")
async def api_events():
    return get_state()["events"]


@app.get("/api/logs")
async def api_logs():
    return get_state()["logs"]


@app.get("/api/traffic/{node}")
async def api_traffic(node: str):
    node = node.upper()
    if not node_exists(node):
        return {
            "error": "Unknown node",
            "available_nodes": list(system_state["nodes"].keys()),
        }

    return {
        "node": node,
        "traffic": get_state()["nodes"][node]["traffic"],
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    websocket_clients.add(websocket)

    try:
        # Initial complete state.
        await websocket.send_json(get_state())

        # Keep the socket alive. Frontend may send a heartbeat.
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        websocket_clients.discard(websocket)



# ============================================================
# OPTIONAL PRODUCTION FRONTEND
# ============================================================

if FRONTEND_DIST.exists():
    try:
        from fastapi.staticfiles import StaticFiles

        assets_dir = FRONTEND_DIST / "assets"
        index_file = FRONTEND_DIST / "index.html"

        if assets_dir.exists():
            app.mount(
                "/assets",
                StaticFiles(directory=assets_dir),
                name="assets",
            )

        if index_file.exists():

            @app.get("/dashboard")
            async def production_dashboard():
                return FileResponse(index_file)

    except Exception:
        # Missing/broken frontend assets must never prevent
        # the API and serial receiver from starting.
        pass


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info",
    )
