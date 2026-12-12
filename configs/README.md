# Configuration minimale des équipements

Extraits indicatifs pour que les équipements envoient leurs journaux au collecteur et acceptent les connexions SSH de l'API Netmiko. Adapter les noms d'interfaces et remplacer les mots de passe.

## FortiGate (FW-EDGE, 10.10.99.1)

```text
config log syslogd setting
    set status enable
    set server "10.10.99.10"
    set port 514
end
config log syslogd filter
    set severity information
end
config system interface
    edit "<interface_management>"
        set ip 10.10.99.1 255.255.255.0
        set allowaccess ping ssh https
    next
end
```

## Routeur Cisco IOU (10.10.99.2)

```text
hostname R-CORE
ip domain-name lab.local
crypto key generate rsa modulus 2048
ip ssh version 2
username netops privilege 15 secret <MOT_DE_PASSE>
enable secret <MOT_DE_PASSE_ENABLE>
!
interface Ethernet0/0
 ip address 10.10.99.2 255.255.255.0
 no shutdown
interface Ethernet0/1
 ip address 192.168.10.1 255.255.255.0
 no shutdown
!
logging host 10.10.99.10
logging trap notifications
!
line vty 0 4
 login local
 transport input ssh
```

Les identifiants correspondants se déclarent dans `netsecops-bridge/devices.json` (modèle : `devices.example.json`).
