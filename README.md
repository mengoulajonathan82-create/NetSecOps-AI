# NetSecOps-AI

### Automatisation intelligente de la supervision et de la réponse aux incidents réseau

![GNS3](https://img.shields.io/badge/Lab-GNS3-2C7A3F)
![n8n](https://img.shields.io/badge/Orchestration-n8n-EA4B71)
![Python](https://img.shields.io/badge/Python-Netmiko%20%7C%20FastAPI-3776AB)
![Gemini](https://img.shields.io/badge/IA-Google%20Gemini-4285F4)
![Telegram](https://img.shields.io/badge/Alertes-Telegram-26A5E4)
![Statut](https://img.shields.io/badge/Statut-Prototype%20de%20laboratoire-yellow)

![Présentation du projet NetSecOps](screenshots/infographie-netsecops.jpg)

**NetSecOps-AI** est un laboratoire qui réunit administration réseau, cybersécurité, automatisation et intelligence artificielle. Une chaîne automatisée reçoit les événements Syslog des équipements, collecte leur état réel en SSH, fait analyser l'incident par Google Gemini, écarte les faux positifs, alerte l'équipe sur Telegram puis applique une remédiation contrôlée.

> Projet réalisé dans un environnement de simulation. Les adresses IP sont des adresses de laboratoire. Ne pas réutiliser ces configurations telles quelles en production.

## Sommaire

- [Objectif](#objectif)
- [Architecture et technologies](#architecture-et-technologies)
- [Fonctionnement du pipeline](#fonctionnement-du-pipeline)
- [Garde-fous](#garde-fous)
- [Résultats observés](#résultats-observés)
- [Arborescence](#arborescence)
- [Mise en route](#mise-en-route)
- [Limites et perspectives](#limites-et-perspectives)

## Objectif

Concevoir un environnement réseau segmenté et développer une chaîne automatisée capable de recevoir, analyser et traiter les événements réseau afin de faciliter la détection et la gestion des incidents.

## Architecture et technologies

| Composant | Rôle |
|---|---|
| **GNS3** | Simulation et conception de l'infrastructure réseau |
| **FortiGate (FW-EDGE)** | Pare-feu de bordure, segmentation LAN / DMZ / Management |
| **Cisco IOU (routeur)** | Routage entre le segment Management et le LAN |
| **Syslog** | Collecte des événements et notifications des équipements |
| **n8n** | Orchestration et automatisation du workflow |
| **Netmiko + FastAPI** | Interaction avec les équipements réseau via SSH |
| **Google Gemini** | Analyse et contextualisation des événements |
| **Telegram Bot** | Transmission des alertes et notifications de suivi |

![Architecture réseau GNS3](screenshots/architecture-gns3.png)

| Segment | Réseau | Éléments |
|---|---|---|
| WAN | 192.168.122.0/24 (NAT GNS3) | Sortie Internet du pare-feu |
| DMZ | 172.16.10.0/24 | SRV-WEB (nginx) `172.16.10.10` |
| Management | 10.10.99.0/24 | FortiGate `10.10.99.1`, routeur IOU `10.10.99.2`, serveur NetSecOps (Docker) `10.10.99.10` |
| LAN | 192.168.10.0/24 | Passerelle IOU `192.168.10.1`, PC1 (VPCS), PC-CLIENT-1 (Firefox) |

Le serveur NetSecOps (`10.10.99.10`) héberge trois conteneurs : **n8n**, le **collecteur Syslog** et l'**API Netmiko**. Détails dans [docs/architecture.md](docs/architecture.md).

## Fonctionnement du pipeline

![Workflow n8n](screenshots/workflow-n8n.png)

```mermaid
flowchart LR
    EQ[FortiGate / Routeur IOU] -- Syslog UDP 514 --> COL[syslog_collector.py]
    COL -- POST webhook --> N8N[n8n]
    N8N -- show / get --> API[netmiko_api.py]
    API -- SSH --> EQ
    N8N -- prompt + diagnostic --> GEM[Google Gemini]
    N8N -- alerte / confirmation --> TG[Telegram]
    N8N -- commandes de correction --> API
```

1. **Réception** d'un événement Syslog via Webhook (filtré et dédoublonné par le collecteur).
2. **Préparation du contexte** : type d'équipement (`cisco_ios` ou `fortinet`) et commandes de diagnostic adaptées.
3. **Diagnostic technique** avec Netmiko (mode lecture seule).
4. **Analyse de l'événement par l'IA** (Gemini 2.5 Flash, réponse JSON imposée).
5. **Parsing et structuration** de la réponse : `incident_type`, `criticity`, `root_cause`, `impact`, `remediation_commands`.
6. **Filtrage des faux positifs**.
7. **Transmission de l'alerte** sur Telegram.
8. **Exécution corrective** via l'API Netmiko (mode configuration).
9. **Notification de suivi** avec le journal CLI.

Description nœud par nœud : [docs/workflow.md](docs/workflow.md).

<p align="center"><img src="screenshots/alerte-telegram.jpg" alt="Alerte et remédiation reçues sur Telegram" width="320"></p>

## Garde-fous

Une commande proposée par une IA ne doit jamais être exécutée sans contrôle. Le projet empile trois niveaux de protection :

| Niveau | Où | Rôle |
|---|---|---|
| Collecteur | `syslog_collector.py` | Seuil de sévérité, liste de messages ignorés (connexions admin, `CONFIG_I`…), anti-doublon de 15 s |
| Prompt | Nœud *Analyse Gemini* | Règles strictes : serveur d'admin légitime, interfaces revenues `up` = faux positif, syntaxe par constructeur, interdits explicites |
| API | `netmiko_api.py` | Équipements connus seulement ; refus (HTTP 403) des commandes dangereuses : `reload`, `erase`, `delete`, `format`, `execute reboot`, interfaces de management, `config system admin`, `trusthost` |

Ces garde-fous viennent des tests : lors d'un essai, l'IA a proposé de modifier le compte administrateur du FortiGate (`config system admin` / `set trusthost1`). Cette catégorie de commandes est désormais bloquée à la fois dans le prompt et dans l'API.

## Résultats observés

Les tests réalisés permettent de démontrer :

- la remontée des événements réseau ;
- l'identification du type et de la sévérité d'un événement ;
- l'analyse contextuelle des incidents ;
- la distinction entre certains événements normaux et les situations nécessitant une intervention ;
- l'intégration d'une chaîne automatisée de diagnostic et de réponse.

## Arborescence

```text
NetSecOps-AI/
├── n8n/                     # n8n + Traefik (docker compose)
├── netsecops-bridge/        # Collecteur Syslog + API Netmiko (docker compose)
│   ├── syslog_collector.py
│   ├── netmiko_api.py
│   └── devices.example.json # modèle d'identifiants SSH (devices.json non versionné)
├── workflows/               # Exports n8n nettoyés (sans secrets)
├── gns3/NetSecOps.gns3      # Topologie GNS3 2.2 (images d'équipements non fournies)
├── configs/                 # Configuration minimale des équipements (Syslog, SSH)
├── docs/                    # Architecture et description du workflow
└── screenshots/
```

## Mise en route

**Prérequis** : GNS3 2.2 avec GNS3 VM, une image FortiGate VM (7.4.x) et une image Cisco IOU L3 (non fournies), une machine Linux avec Docker reliée au segment Management en `10.10.99.10`, une clé API Gemini (Google AI Studio) et un bot Telegram (@BotFather).

1. **Topologie** : ouvrir `gns3/NetSecOps.gns3` dans GNS3 et associer les images.
2. **Équipements** : activer Syslog vers `10.10.99.10:514` et SSH (voir [configs/](configs/README.md)).
3. **n8n** (garder le nom de dossier `n8n` : le bridge rejoint le réseau Docker `n8n_default`) :
   ```bash
   cd n8n
   cp .env.example .env        # adapter N8N_HOST
   docker compose up -d
   ```
4. **Bridge NetSecOps** :
   ```bash
   cd netsecops-bridge
   cp devices.example.json devices.json   # renseigner les identifiants SSH du lab
   docker compose up -d --build
   ```
5. **Workflow** : importer `workflows/NetSecOps-Linear-Pipeline.json`, remplacer les valeurs factices (voir [workflows/README.md](workflows/README.md)) puis activer le workflow.
6. **Test** : couper une interface du routeur (`shutdown`) ou simuler un événement :
   ```bash
   curl -X POST http://<N8N_HOST>/webhook/network-alert \
     -H "Content-Type: application/json" \
     -d '{"timestamp":"2026-12-11T18:57:02Z","device_ip":"10.10.99.2","severity":3,"raw_log":"%LINK-3-UPDOWN: Interface Ethernet0/1, changed state to down"}'
   ```

## Limites et perspectives

Prototype de laboratoire, non durci pour la production :

- l'API Netmiko n'a pas d'authentification : elle ne doit être joignable que depuis le réseau d'administration ;
- n8n est servi en HTTP (`N8N_SECURE_COOKIE=false`) et Traefik monte le socket Docker ;
- la protection des commandes repose sur une liste noire ; une liste blanche par type d'incident serait plus sûre.

Pistes d'évolution :

- validation humaine sur Telegram avant tout correctif (prototype dans `workflows/NetSecOps-Autonomous-Triage.json`) ;
- journalisation des décisions de l'IA et des commandes exécutées ;
- scénarios d'attaque depuis une machine Kali simulée ;
- mesure de la précision de classification sur un jeu d'événements de référence.

## Vision

Ce projet illustre le potentiel de convergence entre administration réseau, cybersécurité, automatisation et intelligence artificielle. L'ambition est de contribuer à l'évolution des infrastructures réseau vers des environnements plus intelligents, réactifs et capables d'assister les équipes techniques dans leurs opérations quotidiennes.

> La cybersécurité ne consiste plus uniquement à détecter les incidents, mais également à améliorer la capacité à les comprendre et à y répondre.
