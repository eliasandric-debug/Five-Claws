import os
import json
import secrets
from pathlib import Path
from functools import wraps
from flask import (
    Flask, render_template_string, request, jsonify,
    session, redirect, url_for, abort
)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", secrets.token_hex(32))

API_KEY = os.getenv("FIVE_CLAWS_API_KEY", "")
DATA_FILE = Path("five_claws_web.json")

MODULES = {
    "overview": ("Overview", "⌂"),
    "moderation": ("Moderation", "🛡"),
    "tickets": ("Tickets", "🎫"),
    "leveling": ("Leveling", "🏆"),
    "voice": ("Voice Manager", "🎙"),
    "welcome": ("Welcome", "👋"),
    "killfeed": ("Killfeed", "⚔"),
    "announcements": ("Announcements", "📢"),
    "embed": ("Embed Builder", "✉"),
    "brand": ("Brand Profile", "🎨"),
}

DEFAULTS = {
    "welcome_channel": "",
    "welcome_message": "Welcome {user} to {server}!",
    "ticket_category": "",
    "ticket_channel": "",
    "voice_channel": "",
    "voice_category": "",
    "killfeed_channel": "",
    "stream_channel": "",
    "brand_color": "#e43c4b",
    "brand_author": "FIVE CLAWS",
    "brand_footer": "Powered by FIVE CLAWS",
}


def load_data():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def save_data(data):
    DATA_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def get_settings(guild_id):
    data = load_data()
    settings = data.get(str(guild_id), DEFAULTS.copy())
    return {**DEFAULTS, **settings}


def save_settings(guild_id, settings):
    data = load_data()
    data[str(guild_id)] = settings
    save_data(data)


def api_auth(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not API_KEY:
            return jsonify(error="API key is not configured"), 503

        supplied = request.headers.get("X-Five-Claws-Key", "")
        if not secrets.compare_digest(supplied, API_KEY):
            abort(401)

        return func(*args, **kwargs)
    return wrapper


HTML = r"""
<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FIVE CLAWS | Dashboard</title>
<style>
*{box-sizing:border-box}
:root{--bg:#090a0d;--panel:#111318;--panel2:#171920;--border:#292c35;--red:#e43c4b;--muted:#9295a1}
body{margin:0;background:var(--bg);color:white;font-family:Arial,sans-serif}
.layout{display:flex;min-height:100vh}
.sidebar{width:245px;background:#0d0e12;border-right:1px solid var(--border);padding:24px 14px;position:fixed;inset:0 auto 0 0;overflow:auto}
.logo{font-size:23px;font-weight:900;letter-spacing:2px;padding:8px 12px 30px}
.logo span,.red{color:var(--red)}
.label{font-size:10px;color:#666b78;letter-spacing:2px;padding:14px 12px}
.nav a{display:flex;gap:12px;align-items:center;color:#a7a9b2;text-decoration:none;padding:13px 12px;margin:4px 0;border-radius:8px;font-size:14px}
.nav a:hover,.nav a.active{background:#241519;color:white;border-left:3px solid var(--red)}
.nav-icon{width:20px;text-align:center}
.sidebar-bottom{border-top:1px solid var(--border);margin-top:30px;padding:18px 12px;color:#777;font-size:12px}
.main{margin-left:245px;width:calc(100% - 245px);padding:28px 4%}
.topbar{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--border);padding-bottom:20px;gap:12px}
.topbar h2{font-size:18px}
.discord,.btn{background:var(--red);color:white;text-decoration:none;padding:12px 17px;border-radius:7px;border:0;font-weight:bold;cursor:pointer;display:inline-block}
.discord:hover,.btn:hover{background:#bd2938}
.welcome{margin:38px 0 28px}
.welcome small{color:var(--red);letter-spacing:3px;font-size:11px;font-weight:bold}
.welcome h1{font-size:36px;margin:12px 0}
p{color:var(--muted);line-height:1.7}
.server{background:linear-gradient(120deg,#211216,#14151b);border:1px solid #48232b;border-radius:12px;padding:22px;margin-bottom:25px}
.server strong{font-size:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:15px}
.card{background:var(--panel);border:1px solid var(--border);padding:21px;border-radius:11px;transition:.2s}
.card:hover{border-color:#74313b;transform:translateY(-2px)}
.card-icon{font-size:22px;margin-bottom:15px}
.card h3{font-size:15px;margin:0 0 8px}
.card p{font-size:12px;min-height:38px}
.card a{color:#f07883;text-decoration:none;font-size:12px}
.panel{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:24px;max-width:850px}
.field{margin:17px 0}
label{display:block;color:#bbb;font-size:13px;margin-bottom:8px}
input,textarea,select{width:100%;background:#090a0d;border:1px solid var(--border);border-radius:7px;padding:12px;color:white;font:inherit}
textarea{min-height:110px;resize:vertical}
input:focus,textarea:focus{outline:1px solid var(--red)}
.actions{display:flex;gap:10px;flex-wrap:wrap}
.preview{border:1px solid var(--border);border-left:4px solid var(--red);padding:18px;border-radius:8px;background:#0b0c10;margin-top:18px}
.notice{color:#e6a1a8;font-size:12px;margin-top:15px}
footer{border-top:1px solid var(--border);margin-top:40px;padding-top:20px;color:#626672;font-size:12px}
@media(max-width:750px){.sidebar{width:65px;padding:15px 7px}.logo{font-size:0;padding:10px 5px 25px}.logo:after{content:"FC";color:var(--red);font-size:20px}.label,.nav-text,.sidebar-bottom{display:none}.nav a{justify-content:center;padding:14px 5px}.main{margin-left:65px;width:calc(100% - 65px);padding:18px 13px}.welcome h1{font-size:27px}}
</style>
</head>
<body>
<div class="layout">
<aside class="sidebar">
<div class="logo">FIVE <span>CLAWS</span></div>
<div class="label">MAIN MENU</div>
<nav class="nav">
{% for key,item in modules.items() %}
<a href="{{ url_for('dashboard', page=key) }}" class="{% if page==key %}active{% endif %}">
<span class="nav-icon">{{ item[1] }}</span><span class="nav-text">{{ item[0] }}</span>
</a>
{% endfor %}
</nav>
<div class="sidebar-bottom">FIVE CLAWS<br>Control Panel</div>
</aside>
<main class="main">
<header class="topbar">
<h2>Dashboard / {{ title }}</h2>
<a class="discord" href="https://discord.gg/mRY7pang8V" target="_blank" rel="noopener">Discord ↗</a>
</header>
<section class="welcome">
<small>FIVE CLAWS CONTROL PANEL</small>
<h1>One bot. <span class="red">All tools.</span></h1>
<p>Manage your Discord community from one central dashboard.</p>
</section>
{% if page=="overview" %}
<div class="server">
<strong>⚡ Your Discord Server</strong>
<p>Lokale Dashboard-Vorschau. Discord OAuth2 und Serverauswahl werden separat eingerichtet.</p>
</div>
<h3>Your Modules</h3>
<div class="grid">
{% for key,item in modules.items() if key!="overview" %}
<div class="card">
<div class="card-icon">{{ item[1] }}</div><h3>{{ item[0] }}</h3>
<p>Open your {{ item[0] }} settings.</p>
<a href="{{ url_for('dashboard',page=key) }}">Open module →</a>
</div>
{% endfor %}
</div>
{% elif page=="moderation" %}
<div class="panel"><h2>🛡 Moderation</h2>
<p>Moderation commands are currently managed through the Discord bot.</p>
<p>Available bot commands: /mod kick, /mod ban, /mod timeout, /mod warn, /mod warnings.</p>
<div class="notice">Aktionen benötigen die Bot-API und eine zusätzliche Berechtigungsprüfung.</div></div>
{% elif page=="embed" %}
<div class="panel"><h2>✉ Embed Builder</h2>
<div class="field"><label>Embed-Titel</label><input id="embedTitle" placeholder="FIVE CLAWS ANNOUNCEMENT"></div>
<div class="field"><label>Beschreibung</label><textarea id="embedDescription" placeholder="Deine Nachricht..."></textarea></div>
<div class="field"><label>Farbe</label><input id="embedColor" type="color" value="#e43c4b"></div>
<div class="field"><label>Button-Text (optional)</label><input id="buttonLabel" placeholder="Join Discord"></div>
<div class="field"><label>Button-URL (optional)</label><input id="buttonUrl" placeholder="https://discord.gg/..."></div>
<button class="btn" onclick="previewEmbed()">Vorschau aktualisieren</button>
<div class="preview"><strong id="previewTitle">Embed Preview</strong><p id="previewDescription">Deine Beschreibung erscheint hier.</p></div>
<div class="notice">Dies ist eine Vorschau. Das Senden an Discord wird nach Einrichtung der Bot-API aktiviert.</div>
</div>
{% elif page in ["tickets","leveling","voice","welcome","killfeed","announcements","brand"] %}
<div class="panel">
<h2>{{ modules[page][1] }} {{ title }}</h2>
<form method="post" action="{{ url_for('save_module',page=page) }}">
{% if page=="tickets" %}
<div class="field"><label>Ticket-Kategorie-ID</label><input name="ticket_category" value="{{ settings.ticket_category }}"></div>
<div class="field"><label>Panel-Kanal-ID</label><input name="ticket_channel" value="{{ settings.ticket_channel }}"></div>
{% elif page=="voice" %}
<div class="field"><label>Erstellen-Voice-Channel-ID</label><input name="voice_channel" value="{{ settings.voice_channel }}"></div>
<div class="field"><label>Voice-Kategorie-ID</label><input name="voice_category" value="{{ settings.voice_category }}"></div>
{% elif page=="welcome" %}
<div class="field"><label>Welcome-Kanal-ID</label><input name="welcome_channel" value="{{ settings.welcome_channel }}"></div>
<div class="field"><label>Nachricht ({user} und {server} möglich)</label><textarea name="welcome_message">{{ settings.welcome_message }}</textarea></div>
{% elif page=="killfeed" %}
<div class="field"><label>Killfeed-Kanal-ID</label><input name="killfeed_channel" value="{{ settings.killfeed_channel }}"></div>
{% elif page=="announcements" %}
<div class="field"><label>Stream-Ankündigungskanal-ID</label><input name="stream_channel" value="{{ settings.stream_channel }}"></div>
{% elif page=="brand" %}
<div class="field"><label>Brand-Farbe</label><input name="brand_color" type="color" value="{{ settings.brand_color }}"></div>
<div class="field"><label>Autor</label><input name="brand_author" value="{{ settings.brand_author }}"></div>
<div class="field"><label>Footer</label><input name="brand_footer" value="{{ settings.brand_footer }}"></div>
{% elif page=="leveling" %}
<p>Dein Bot vergibt derzeit XP für Nachrichten. Die Level-Daten werden in der Bot-Datenbank gespeichert.</p>
{% endif %}
<button class="btn" type="submit">Einstellungen lokal speichern</button>
</form>
<div class="notice">Diese Einstellungen werden zunächst auf dem Website-Server gespeichert. Sie ändern den Discord-Bot erst nach Einrichtung der API-Verbindung.</div>
</div>
{% endif %}
<footer>© 2026 FIVE CLAWS · ONE BOT. ALL TOOLS.</footer>
</main>
</div>
<script>
function previewEmbed(){
 document.getElementById("previewTitle").textContent =
 document.getElementById("embedTitle").value || "Embed Preview";
 document.getElementById("previewDescription").textContent =
 document.getElementById("embedDescription").value || "Deine Beschreibung erscheint hier.";
 document.querySelector(".preview").style.borderLeftColor =
 document.getElementById("embedColor").value;
}
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return redirect(url_for("dashboard", page="overview"))


@app.route("/dashboard")
def dashboard():
    page = request.args.get("page", "overview")
    if page not in MODULES:
        abort(404)

    settings = get_settings("local-preview")
    return render_template_string(
        HTML,
        modules=MODULES,
        page=page,
        title=MODULES[page][0],
        settings=type("Settings", (), settings)()
    )


@app.route("/save/<page>", methods=["POST"])
def save_module(page):
    if page not in MODULES:
        abort(404)

    settings = get_settings("local-preview")
    allowed = {
        "tickets": ["ticket_category", "ticket_channel"],
        "voice": ["voice_channel", "voice_category"],
        "welcome": ["welcome_channel", "welcome_message"],
        "killfeed": ["killfeed_channel"],
        "announcements": ["stream_channel"],
        "brand": ["brand_color", "brand_author", "brand_footer"],
        "leveling": [],
    }

    for key in allowed.get(page, []):
        value = request.form.get(key, "").strip()
        if len(value) > 2000:
            abort(400)
        settings[key] = value

    if page == "brand":
        color = settings["brand_color"]
        if not (len(color) == 7 and color.startswith("#")):
            abort(400)

    save_settings("local-preview", settings)
    return redirect(url_for("dashboard", page=page))


@app.route("/api/health")
def api_health():
    return jsonify(status="online", service="FIVE CLAWS Website")


@app.route("/api/settings/<int:guild_id>", methods=["GET", "POST"])
@api_auth
def api_settings(guild_id):
    if request.method == "GET":
        return jsonify(get_settings(guild_id))

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="JSON object required"), 400

    settings = get_settings(guild_id)
    for key in DEFAULTS:
        if key in payload and isinstance(payload[key], str):
            if len(payload[key]) > 2000:
                return jsonify(error=f"{key} is too long"), 400
            settings[key] = payload[key]

    save_settings(guild_id, settings)
    return jsonify(ok=True, settings=settings)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)