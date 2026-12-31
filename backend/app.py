"""GasGuard MQTT collector and read-only dashboard prototype."""
import json
import os
import sqlite3
import time
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

try:
    import paho.mqtt.client as mqtt
except ImportError:
    mqtt = None

MQTT_HOST=os.getenv("GASGUARD_MQTT_HOST","broker.hivemq.com")
MQTT_PORT=int(os.getenv("GASGUARD_MQTT_PORT","1883"))
MQTT_TOPIC=os.getenv("GASGUARD_MQTT_TOPIC","gasguard/amani-7f3k/status")
DB_PATH=Path(os.getenv("GASGUARD_DB_PATH","events.db"))
VALID_STATES={"SAFE","ALARM","FAULT"}
mqtt_client=None

def connect_db():
    db=sqlite3.connect(DB_PATH,timeout=10)
    db.execute("""CREATE TABLE IF NOT EXISTS events(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      timestamp REAL NOT NULL,
      state TEXT NOT NULL CHECK(state IN ('SAFE','ALARM','FAULT')),
      raw INTEGER NOT NULL CHECK(raw BETWEEN 0 AND 4095))""")
    return db

@contextmanager
def db_session():
    db=connect_db()
    try:
        with db:
            yield db
    finally:
        db.close()

def save(payload):
    """Validate and persist one JSON telemetry message."""
    try:
        data=json.loads(payload)
        state=data["state"]
        raw=data["raw"]
        if state not in VALID_STATES or isinstance(raw,bool):
            return False
        raw=int(raw)
        if not 0 <= raw <= 4095:
            return False
    except (ValueError,TypeError,KeyError,UnicodeDecodeError,json.JSONDecodeError):
        return False
    with db_session() as db:
        db.execute("INSERT INTO events(timestamp,state,raw) VALUES(?,?,?)",
                   (time.time(),state,raw))
    return True

def read_events(limit=50):
    limit=max(1,min(int(limit),100))
    with db_session() as db:
        rows=db.execute("SELECT timestamp,state,raw FROM events ORDER BY timestamp DESC,id DESC LIMIT ?",
                        (limit,)).fetchall()
    return [{"t":t,"state":s,"raw":r} for t,s,r in rows]

def on_connect(client,userdata,flags,reason_code,properties):
    if not getattr(reason_code,"is_failure",False):
        client.subscribe(MQTT_TOPIC)

def on_message(client,userdata,message):
    save(message.payload)

@asynccontextmanager
async def lifespan(application):
    global mqtt_client
    with db_session():
        pass
    if mqtt is not None:
        mqtt_client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        mqtt_client.on_connect=on_connect
        mqtt_client.on_message=on_message
        mqtt_client.connect_async(MQTT_HOST,MQTT_PORT,60)
        mqtt_client.loop_start()
    try:
        yield
    finally:
        if mqtt_client is not None:
            mqtt_client.loop_stop()
            mqtt_client.disconnect()
            mqtt_client=None

app=FastAPI(title="GasGuard API",version="1.0.0",lifespan=lifespan)

@app.get("/health")
def health():
    connected=bool(mqtt_client and mqtt_client.is_connected())
    return {"status":"ok","mqtt":"connected" if connected else "disconnected",
            "mqtt_library_available":mqtt is not None,"topic":MQTT_TOPIC}

@app.get("/events")
def events(limit:int=Query(default=50,ge=1,le=100)):
    return read_events(limit)

@app.get("/",response_class=HTMLResponse)
def page():
    return """<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GasGuard monitor</title>
<style>body{font:16px system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem;color:#18212f}
.muted{color:#657184}.state{font-size:2rem;font-weight:700;margin:1rem 0}
li{padding:.45rem 0;border-bottom:1px solid #e5e7eb}</style></head><body>
<h1>GasGuard</h1><p class="muted">Prototype telemetry monitor — not a certified safety device</p>
<div id="state" class="state">Waiting for telemetry…</div><p id="detail" class="muted">Connecting</p>
<h2>Recent events</h2><ul id="log"></ul><script>
const stateEl=document.getElementById('state'),detailEl=document.getElementById('detail'),logEl=document.getElementById('log');
async function refresh(){try{
 const response=await fetch('/events?limit=30',{cache:'no-store'});if(!response.ok)throw Error('HTTP '+response.status);
 const rows=await response.json();if(!rows.length){stateEl.textContent='NO DATA';stateEl.style.color='#64748b';
 detailEl.textContent='No MQTT events received.';logEl.replaceChildren();return;}
 const latest=rows[0],age=Date.now()/1000-latest.t,offline=age>15;
 stateEl.textContent=offline?'OFFLINE — last '+latest.state:latest.state;
 stateEl.style.color=offline?'#64748b':latest.state==='SAFE'?'#15803d':'#b91c1c';
 detailEl.textContent='Latest raw reading: '+latest.raw+' — '+Math.round(age)+'s ago';
 logEl.replaceChildren(...rows.map(row=>{const li=document.createElement('li');
 li.textContent=new Date(row.t*1000).toLocaleTimeString()+' — '+row.state+' — raw '+row.raw;return li;}));
 }catch(error){stateEl.textContent='API UNAVAILABLE';stateEl.style.color='#64748b';detailEl.textContent=String(error);}}
refresh();setInterval(refresh,2000);
</script></body></html>"""
