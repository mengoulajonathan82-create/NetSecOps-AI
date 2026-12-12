import socketserver, re, os, time, requests
from datetime import datetime, timezone

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://n8n-n8n-1:5678/webhook/network-alert")
SYSLOG_REGEX = re.compile(r"^<(?P<pri>\d+)>(?P<message>.*)$")
MNEMONIC_REGEX = re.compile(r"(%[A-Z0-9_-]+:.*)$")
FORTI_REGEX = re.compile(r'logid="(?P<logid>\d+)".*?msg="(?P<msg>[^"]+)"')
LAST_SEEN = {}

class SyslogUDPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        raw_data = self.request[0].strip().decode("utf-8", errors="replace")
        source_ip = self.client_address[0]
        match = SYSLOG_REGEX.match(raw_data)
        if not match:
            return
        severity = int(match.group("pri")) & 7
        message = match.group("message")
        max_sev = 6 if source_ip == "10.10.99.1" else 5
        ignored = (
            "SYS-5-CONFIG_I", "%SSH-",
            "Admin login", "Admin logout",
            "Edit system.interface", "Object attribute configured", "Attribute configured"
        )
        if severity > max_sev or any(x in message for x in ignored):
            return
        clean_msg = MNEMONIC_REGEX.search(message)
        forti_msg = FORTI_REGEX.search(message)
        if clean_msg:
            key_part = clean_msg.group(1)
        elif forti_msg:
            key_part = f"{forti_msg.group('logid')}:{forti_msg.group('msg')}"
        else:
            key_part = message
        dedup_key = f"{source_ip}:{key_part}"
        now = time.time()
        if now - LAST_SEEN.get(dedup_key, 0) < 15:
            return
        LAST_SEEN[dedup_key] = now
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "device_ip": source_ip,
            "severity": severity,
            "raw_log": message
        }
        try:
            resp = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=5)
            print(f"[TRANSMIS {resp.status_code}] {source_ip} (Sev {severity}): {message}", flush=True)
        except requests.RequestException as err:
            print(f"[ERREUR WEBHOOK] {err}", flush=True)

if __name__ == "__main__":
    with socketserver.ThreadingUDPServer(("0.0.0.0", 514), SyslogUDPHandler) as server:
        print("Collecteur Syslog actif sur UDP/514...", flush=True)
        server.serve_forever()
