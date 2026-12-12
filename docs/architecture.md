# Architecture du laboratoire

![Topologie GNS3](../screenshots/architecture-gns3.png)

## Plan d'adressage

| Segment | Réseau | Équipement | Adresse |
|---|---|---|---|
| WAN | 192.168.122.0/24 | Nœud NAT GNS3 (Cloud1) | 192.168.122.1 |
| DMZ | 172.16.10.0/24 | SRV-WEB (conteneur `nginx:alpine`) | 172.16.10.10 |
| Management | 10.10.99.0/24 | FW-EDGE (FortiGate VM 7.4.7) | 10.10.99.1 |
| Management | 10.10.99.0/24 | Routeur Cisco IOU L3, `Ethernet0/0` | 10.10.99.2 |
| Management | 10.10.99.0/24 | Serveur NetSecOps (Docker), via le nœud Cloud « INTERCONTINENTAL » | 10.10.99.10 |
| LAN | 192.168.10.0/24 | Routeur Cisco IOU L3, `Ethernet0/1` (passerelle) | 192.168.10.1 |
| LAN | 192.168.10.0/24 | PC1 (VPCS), PC-CLIENT-1 (`gns3/webterm`) | DHCP / statique |

Le FortiGate assure la séparation des zones (WAN, DMZ, Management). Le routeur IOU relie le segment Management au LAN.

## Services sur le serveur NetSecOps

| Conteneur | Port exposé | Rôle |
|---|---|---|
| `syslog-collector` | `10.10.99.10:514/udp` | Reçoit les journaux, filtre, dédoublonne et les transmet au webhook n8n |
| `netmiko-api` | `10.10.99.10:8000/tcp` | `POST /execute` : commandes SSH en lecture seule ou en configuration |
| `n8n` | `127.0.0.1:5678` (publié via Traefik sur `:80`) | Orchestration du workflow |
| `traefik` | `:80` | Reverse proxy vers n8n |

Tous les conteneurs partagent le réseau Docker `n8n_default` : n8n joint l'API par `http://netmiko-api:8000`, le collecteur joint n8n par `http://n8n-n8n-1:5678`.

## Flux

| Source | Destination | Protocole | Objet |
|---|---|---|---|
| FortiGate, routeur IOU | 10.10.99.10 | UDP 514 | Journaux Syslog |
| syslog-collector | n8n | HTTP (réseau Docker) | Webhook `/webhook/network-alert` |
| n8n | netmiko-api | HTTP (réseau Docker) | Diagnostic et correctifs |
| netmiko-api | 10.10.99.1, 10.10.99.2 | SSH 22 | Commandes CLI |
| n8n | generativelanguage.googleapis.com | HTTPS | Analyse Gemini |
| n8n | api.telegram.org | HTTPS | Alertes et confirmations |

## Filtrage côté collecteur

- Sévérité retenue : ≤ 5 (*notice*) pour le routeur, ≤ 6 (*information*) pour le FortiGate (`10.10.99.1`).
- Messages ignorés : `SYS-5-CONFIG_I`, `%SSH-`, connexions et déconnexions admin, modifications d'attributs FortiOS.
- Anti-doublon : un même message d'un même équipement n'est transmis qu'une fois toutes les 15 secondes.
