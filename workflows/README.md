# Workflows n8n

| Fichier | Description |
|---|---|
| `NetSecOps-Linear-Pipeline.json` | Pipeline principal (9 nœuds) : Webhook → contexte → diagnostic Netmiko → analyse Gemini (API REST) → parsing → filtre faux positifs → alerte Telegram → correctif → confirmation. |
| `NetSecOps-Autonomous-Triage.json` | Prototype antérieur, non finalisé : nœuds LangChain (Gemini Chat Model + Structured Output Parser) et étape de validation humaine avant correctif. |

## Import

1. Dans n8n : **Workflows → Import from File**.
2. Remplacer les valeurs factices laissées dans l'export :

| Valeur factice | Nœuds concernés | À remplacer par |
|---|---|---|
| `VOTRE_CLE_API_GEMINI` | Analyse Gemini (en-tête `x-goog-api-key`) | Clé API Google AI Studio |
| `botVOTRE_TOKEN_TELEGRAM` | Alerte Telegram, Confirmation Telegram (URL) | `bot<token>` fourni par @BotFather |
| `VOTRE_CHAT_ID` | Alerte Telegram, Confirmation Telegram | Identifiant de la conversation Telegram |

Pour le prototype `Autonomous-Triage`, associer les identifiants n8n **Google Gemini (PaLM) API** et **Telegram API** aux nœuds concernés.

> Bonne pratique : déplacer la clé Gemini et le token Telegram vers des *Credentials* n8n plutôt que de les laisser dans les paramètres des nœuds HTTP.

## Contrat d'entrée du webhook

`POST /webhook/network-alert` (envoyé par `netsecops-bridge/syslog_collector.py`) :

```json
{
  "timestamp": "2026-12-11T18:57:02+00:00",
  "device_ip": "10.10.99.2",
  "severity": 3,
  "raw_log": "%LINK-3-UPDOWN: Interface Ethernet0/1, changed state to up"
}
```

## Sortie attendue de l'IA

```json
{
  "incident_type": "PANNE_RESEAU | ATTAQUE_SECURITE | FAUX_POSITIF",
  "criticity": "CRITIQUE | ELEVEE | MOYENNE",
  "root_cause": "…",
  "impact": "…",
  "remediation_commands": ["interface Ethernet0/1", "no shutdown"]
}
```
