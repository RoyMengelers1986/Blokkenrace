# Blokkenrace op een Raspberry Pi

Een klassikale race waarin studenten met visuele blokken een voertuig over een parcours sturen. De Pi levert de pagina uit en geeft elke zet door aan het grote scherm. Studenten hebben geen account nodig: verbinden met de wifi, QR-code scannen en rijden.

## Wat zit er in deze map

| Bestand | Functie |
|---|---|
| `server.py` | De raceserver (Python, met aiohttp). |
| `static/index.html` | De pagina voor studenten en het grote scherm. |
| `static/uitleg.html` | Uitleg voor de klas: programma, netwerk en de vier richtingen. Te openen via de docentknoppen of op `/uitleg.html`. |
| `static/qrcode.min.js` | Bibliotheek voor de QR-code (qrcodejs, MIT-licentie). |
| `install.sh` | Installeert de server als dienst die vanzelf start. |
| `requirements.txt`, `render.yaml` | Voor online hosten bij Render. |

## Eerst proberen op uw eigen laptop (5 minuten)

Zo test u de race zonder Pi. Alle apparaten moeten op hetzelfde netwerk zitten, bijvoorbeeld thuis.

```
pip install aiohttp
python server.py --pin 4711
```

De server toont het adres voor studenten, het adres voor het grote scherm en de docentcode. Staat Windows een firewallmelding te tonen, sta dan toegang op privénetwerken toe.

## Installatie op de Pi

Uitgangspunt: Raspberry Pi OS (Bookworm of nieuwer) op een Pi 3, 4 of 5.

1. Zet deze map op de Pi, bijvoorbeeld in `/home/<gebruiker>/blokkenrace-pi`.
2. Voer in die map uit, met een zelfgekozen docentcode:

```
chmod +x install.sh
./install.sh 4711
```

Het script installeert `python3-aiohttp` (daarvoor is eenmalig internet nodig) en start de race op poort 80. Na elke herstart van de Pi start de race vanzelf.

## De Pi als wifi-hotspot

Op een schoolnetwerk kunnen apparaten elkaar vaak niet bereiken. Een eigen hotspot op de Pi is daarom het betrouwbaarst.

Let op: de Pi verbreekt hierbij zijn eigen wifi-verbinding. Doe dit met scherm en toetsenbord aan de Pi, of via een netwerkkabel, en niet via SSH over wifi.

```
sudo nmcli device wifi hotspot ifname wlan0 ssid Blokkenrace password "kies-minstens-8-tekens"
sudo nmcli connection modify Hotspot connection.autoconnect yes
```

De Pi is daarna bereikbaar op `http://10.42.0.1/`. De QR-code op het grote scherm verwijst vanzelf naar dit adres.

Hotspot weer uitzetten: `sudo nmcli connection down Hotspot`.

## Een les draaien

1. Zet de Pi aan en wacht ongeveer een minuut.
2. Verbind uw laptop met het netwerk Blokkenrace en open `http://10.42.0.1/#scherm` op het digibord.
3. Vul de docentcode in en klik op Ontgrendel de docentknoppen.
4. Studenten verbinden met het netwerk, scannen de QR-code, kiezen een naam en voertuig en klikken op Doe mee. Tot het startsein oefenen zij op de oefenbaan.
5. Kies een baan en klik op Start de race. Vink Maak willekeurig aan om van de gekozen soort baan elke race een nieuwe, korte variant te krijgen.
6. Met Stop keert iedereen terug naar de startopstelling. Met Verwijder alle rijders begint u met een lege lijst, bijvoorbeeld voor een volgende klas.

## Goed om te weten

- **Telefoons en "geen internet".** De hotspot heeft geen internet. Sommige telefoons schakelen dan terug naar mobiele data en vinden de pagina niet. Laat studenten kiezen voor verbonden blijven, of mobiele data tijdelijk uitzetten.
- **Aantal apparaten.** De ingebouwde wifi van een Pi is niet gemaakt voor een volle klas. Test vooraf met het aantal apparaten dat u verwacht. Lukt dat niet, sluit de Pi dan met een kabel aan op een los wifi-accesspoint.
- **Geheugen.** De race staat alleen in het geheugen. Na een herstart van de Pi of de dienst is de rijderslijst leeg.
- **Zelfde apparaat, zelfde rijder.** De browser onthoudt wie de student is. Een ander apparaat of een privévenster is een nieuwe rijder.
- **Eerlijk spel.** De server controleert de zetten niet opnieuw. Een handige student kan via de ontwikkelhulpmiddelen van de browser valsspelen. Voor een lesactiviteit is dat aanvaardbaar; voor een beoordeling niet.
- **Lettertypen.** Zonder internet gebruikt de pagina de lettertypen van het apparaat zelf.

## Online hosten zonder Pi

De server draait ook bij een hostingdienst of via een tunnel vanaf uw laptop. Studenten gebruiken dan het schoolnetwerk of mobiele data.

### Render (gratis webservice)

1. Zet deze map in een eigen GitHub-repository.
2. Maak een account op render.com, kies New, daarna Blueprint, en wijs de repository aan. Render leest `render.yaml`.
3. Vul bij `BLOKKENRACE_PIN` uw docentcode in. Zo staat de code niet in de repository.
4. Na het bouwen krijgt u een adres dat eindigt op `onrender.com`. Het grote scherm staat op dat adres met `#scherm` erachter.

Let op: de gratis dienst valt na 15 minuten zonder verkeer in slaap en heeft dan ongeveer een minuut nodig om te starten. Open de pagina dus vlak voor de les. Render kan de dienst ook tussendoor herstarten; de rijderslijst is dan leeg.

### Tunnel vanaf uw laptop of de Pi (geen account nodig)

Start de server en open in een tweede venster een tunnel met het programma `cloudflared`:

```
python server.py --pin 4711
cloudflared tunnel --url http://localhost:8080
```

Herstart daarna de server met het getoonde adres, zodat de QR-code klopt:

```
python server.py --pin 4711 --url https://het-getoonde-adres.trycloudflare.com
```

Het adres verandert bij elke nieuwe tunnel en de dienst is bedoeld voor testen, zonder garantie op beschikbaarheid.

## Beheer

| Wat | Opdracht |
|---|---|
| Status bekijken | `sudo systemctl status blokkenrace` |
| Herstarten (ook: race leegmaken) | `sudo systemctl restart blokkenrace` |
| Logboek | `journalctl -u blokkenrace -n 50` |
| Docentcode wijzigen | `./install.sh nieuwecode` |
| Handmatig starten op een andere poort | `python3 server.py --port 8080 --pin 4711` |
| Vast adres in de QR-code | voeg `--url http://10.42.0.1/` toe |

## Wat is getest

- De server en de pagina zijn getest in een browser met een student en een groot scherm: meedoen, starten, een reeks rijden, een botsing en de stand.
- Niet getest: de installatie op een echte Pi, de hotspot, het hosten bij Render, de tunnel en een race met een volle klas. Doe daarom een proef voordat u het in de les gebruikt.
