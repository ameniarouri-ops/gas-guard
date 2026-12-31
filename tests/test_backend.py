import json
import app

def test_valid_event_is_saved_and_returned(tmp_path,monkeypatch):
    monkeypatch.setattr(app,"DB_PATH",tmp_path/"events.db")
    assert app.save(json.dumps({"state":"SAFE","raw":1234}))
    rows=app.read_events()
    assert len(rows)==1 and rows[0]["state"]=="SAFE" and rows[0]["raw"]==1234
    assert rows[0]["t"]>0

def test_rejects_invalid_payloads(tmp_path,monkeypatch):
    monkeypatch.setattr(app,"DB_PATH",tmp_path/"events.db")
    payloads=("not json","{}",'{"state":"UNKNOWN","raw":10}',
              '{"state":"SAFE","raw":-1}','{"state":"SAFE","raw":5000}',
              '{"state":"SAFE","raw":true}')
    for payload in payloads: assert not app.save(payload)
    assert app.read_events()==[]

def test_event_limit_is_bounded(tmp_path,monkeypatch):
    monkeypatch.setattr(app,"DB_PATH",tmp_path/"events.db")
    for raw in range(105): assert app.save(json.dumps({"state":"SAFE","raw":raw}))
    assert len(app.read_events(500))==100
    assert app.read_events(1)[0]["raw"]==104
