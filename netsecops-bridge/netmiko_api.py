import json
import os
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from netmiko import ConnectHandler

app = FastAPI()

# Identifiants SSH par équipement, lus dans un fichier JSON non versionné
# (voir devices.example.json). Format : {"10.10.99.1": {"username": "...", "password": "..."}}
DEVICES_FILE = Path(os.getenv("DEVICES_FILE", "devices.json"))
CREDENTIALS = json.loads(DEVICES_FILE.read_text(encoding="utf-8")) if DEVICES_FILE.exists() else {}

FORBIDDEN_PATTERNS = re.compile(
    r"(reload|write\s+erase|erase|delete|format|factoryreset|execute\s+reboot|Ethernet0/0|GigabitEthernet0/0|port2|config\s+system\s+admin|trusthost)",
    re.IGNORECASE
)

class CommandRequest(BaseModel):
    device_ip: str
    device_type: str
    mode: str
    commands: list[str]

@app.post("/execute")
def execute_cli(req: CommandRequest):
    if req.device_ip not in CREDENTIALS:
        raise HTTPException(status_code=404, detail="Équipement inconnu")
    if req.mode == "config":
        for cmd in req.commands:
            if FORBIDDEN_PATTERNS.search(cmd):
                raise HTTPException(status_code=403, detail=f"Commande bloquée : {cmd}")
    device_params = {
        "device_type": req.device_type,
        "host": req.device_ip,
        "allow_agent": False,
        "use_keys": False,
        **CREDENTIALS[req.device_ip]
    }
    if req.device_type == "cisco_ios":
        device_params["disabled_algorithms"] = {"pubkeys": ["rsa-sha2-256", "rsa-sha2-512"]}
    try:
        with ConnectHandler(**device_params) as conn:
            if "secret" in device_params:
                conn.enable()
            if req.mode == "read_only":
                outputs = [f"--- {cmd} ---\n{conn.send_command(cmd)}" for cmd in req.commands]
                return {"status": "success", "cli_output": "\n\n".join(outputs)}
            elif req.mode == "config":
                output = conn.send_config_set(req.commands)
                return {"status": "applied", "cli_output": output}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
