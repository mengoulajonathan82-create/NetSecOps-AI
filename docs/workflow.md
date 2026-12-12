# Workflow NetSecOps-Linear-Pipeline

![Workflow n8n](../screenshots/workflow-n8n.png)

| # | Nœud | Type | Rôle |
|---|---|---|---|
| 1 | Webhook Alerte Syslog | Webhook (POST `/network-alert`) | Reçoit `timestamp`, `device_ip`, `severity`, `raw_log` |
| 2 | Préparation Contexte | Code | Déduit `device_type` (`fortinet` pour 10.10.99.1, sinon `cisco_ios`) et les commandes de diagnostic |
| 3 | Diagnostic Netmiko | HTTP Request | `POST /execute` en `read_only` |
| 4 | Analyse Gemini | HTTP Request | `gemini-2.5-flash:generateContent`, température 0.1, réponse `application/json` |
| 5 | Parser Réponse IA | Code | Extrait et convertit le JSON renvoyé par le modèle |
| 6 | Filtrer Faux Positifs | IF | Continue seulement si `incident_type` ≠ `FAUX_POSITIF` |
| 7 | Alerte Telegram | HTTP Request | Type, criticité, cause racine, impact, commandes proposées |
| 8 | Exécution Correctif | HTTP Request | `POST /execute` en `config` avec `remediation_commands` |
| 9 | Confirmation Telegram | HTTP Request | Statut et journal CLI de la remédiation |

## Commandes de diagnostic

| Équipement | Commandes |
|---|---|
| Cisco IOS | `show ip interface brief`, `show ip route`, `show logging \| tail 15` |
| FortiOS | `get system interface physical`, `get router info routing-table all`, `diagnose sys session stat` |

## Règles imposées au modèle

1. `10.10.99.10` est le serveur d'administration légitime, jamais un attaquant.
2. Une interface revenue `up` ou une simple modification de configuration est un `FAUX_POSITIF` (aucune commande).
3. Cisco IOS : uniquement des commandes de configuration, jamais de `show` ni `Ethernet0/0`.
4. FortiOS : uniquement un bloc de configuration valide, jamais `get` / `diagnose` / `execute`, ni `port2`, ni `config system admin` / `trusthost`.
5. Une interface tombée (`down`) est une `PANNE_RESEAU`, corrigée en réactivant l'interface (`no shutdown` / `set status up`).

## API Netmiko

`POST /execute`

```json
{
  "device_ip": "10.10.99.2",
  "device_type": "cisco_ios",
  "mode": "read_only",
  "commands": ["show ip interface brief"]
}
```

| Mode | Méthode Netmiko | Réponse |
|---|---|---|
| `read_only` | `send_command` pour chaque commande | `{"status": "success", "cli_output": "…"}` |
| `config` | `send_config_set` (après contrôle des commandes interdites) | `{"status": "applied", "cli_output": "…"}` |

Codes d'erreur : `404` équipement inconnu, `403` commande bloquée, `500` erreur SSH.
