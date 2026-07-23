# Squad Discord Bot v2

## Fajlovi za upload na GitHub:
- `bot.py`
- `requirements.txt`
- `Procfile`

## Railway setup:
1. New Project → Deploy from GitHub repo
2. Variables → dodaj: `DISCORD_TOKEN = tvoj_token`
3. Settings → Start command: `python bot.py`
4. Deploy ✅

## Discord Developer Portal (obavezno!):
Bot tab → Privileged Gateway Intents → uključi:
- ✅ SERVER MEMBERS INTENT
- ✅ MESSAGE CONTENT INTENT

## Kanali (kreiraj na serveru):
- `dobrodošli` — welcome poruke
- `staff-prijave` — staff aplikacije (samo Staff vidi)

## Komande (prefix: `-`):

### 🎮 Igre
| Komanda | Opis |
|---|---|
| `-kaladont start <riječ>` | Pokreni kaladont igru |
| `-kaladont stop` | Završi igru |
| `-brojanje enable/disable/reset` | Upravljanje brojanjem |
| `-pecaj` | Pecanje ribe |
| `-inventar` | Pregled ulova |
| `-prodaj` | Prodaj sav ulov za 🔥 |
| `-ljestvica` | Top 10 bogatih |
| `-slots <ulog>` | Slot mašina |

### 💰 Ekonomija
| Komanda | Opis |
|---|---|
| `-balans [@user]` | Provjeri balans |
| `-daj @user <iznos>` | Pošalji novac |

### 💍 Brak
| Komanda | Opis |
|---|---|
| `-udaj-se @user` | Prijedlog za brak |
| `-partner [@user]` | Bračni status |
| `-razvod` | Razvedi se |

### 🏠 Server
| Komanda | Opis |
|---|---|
| `-pravila` | Pravila servera |
| `-info` | Info o serveru |
| `-userinfo [@user]` | Info o korisniku |
| `-ping` | Latencija bota |
| `-staff` | Prijava za Staff tim |
| `-help` | Lista svih komandi |
