# -*- coding: utf-8 -*-
"""capstone_yd_i40_platform 测试：接入门禁/特征/训练注册/预测降级留痕/服务（14 例）。"""
import importlib
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import i40_platform as pf  # noqa: E402


def _seed_source(tmp, monkeypatch):
    """造一个上册风格源库并指向它。"""
    src = os.path.join(str(tmp), 'datacore.sqlite3')
    conn = sqlite3.connect(src)
    conn.execute('''CREATE TABLE readings(id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id TEXT, workshop TEXT, metric TEXT, value REAL, unit TEXT, device_ts TEXT)''')
    for i in range(40):
        conn.execute('INSERT INTO readings(device_id,workshop,metric,value,unit,device_ts)'
                     ' VALUES(?,?,?,?,?,?)',
                     ('HAN-DIAN-01', '焊装', 'temp', 70 + (i % 9) * 2.0, '℃',
                      '2026-12-09T%02d:%02d:00' % (8 + i // 60, i % 60)))
    # 一条越界值 + 一条缺失
    conn.execute("INSERT INTO readings(device_id,workshop,metric,value,unit,device_ts)"
                 " VALUES('BAD-01','焊装','temp',135.0,'℃','2026-12-09T09:00:00')")
    conn.execute("INSERT INTO readings(device_id,workshop,metric,value,unit,device_ts)"
                 " VALUES('BAD-02','焊装','temp',NULL,'℃','2026-12-09T09:01:00')")
    conn.commit(); conn.close()
    monkeypatch.setattr(pf, 'PDB', os.path.join(str(tmp), 'data', 'platform.sqlite3'))
    return src


def test_ingest_quality_gate(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    r = pf.ingest(src)
    assert r['accepted'] == 40 and r['quarantined'] == 2
    conn = sqlite3.connect(pf.PDB)
    assert conn.execute('SELECT COUNT(*) FROM readings').fetchone()[0] == 40
    # 越界值绝不入主表
    assert conn.execute("SELECT COUNT(*) FROM readings WHERE value>=120").fetchone()[0] == 0


def test_ingest_reproducible(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    pf.ingest(src)
    r2 = pf.ingest(src)
    assert r2['accepted'] == 0  # 唯一键防重：重放只增隔离计数外的新行


def test_features_shape(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    pf.ingest(src)
    conn = sqlite3.connect(pf.PDB)
    f = pf.features(conn, 'HAN-DIAN-01', win=8)
    conn.close()
    assert f is not None and len(f['mean']) == 40 - 8 + 1


def test_features_insufficient(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    pf.ingest(src)
    conn = sqlite3.connect(pf.PDB)
    assert pf.features(conn, 'NO-SUCH-DEV', win=8) is None


def test_train_registers_version(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    pf.ingest(src)
    pf.MODEL_DIR = os.path.join(str(tmp_path), 'models')
    pf.REG = os.path.join(pf.MODEL_DIR, 'registry.json')
    r = pf.train()
    assert r['version'] == 'v1' and 0 < r['f1'] <= 1
    r2 = pf.train()
    assert r2['version'] == 'v2'  # 注册版本递增


def test_predict_ml_mode_with_log(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    pf.ingest(src)
    pf.MODEL_DIR = os.path.join(str(tmp_path), 'models')
    pf.REG = os.path.join(pf.MODEL_DIR, 'registry.json')
    pf.train()
    pf.PDB = pf.PDB
    rec = pf.predict([70.0, 71.0, 72.0, 73.0, 74.0, 75.0, 76.0, 77.0])
    assert rec['mode'] == 'ml' and rec['pred'] in (0, 1) and rec['model_version']
    logf = os.path.join(str(tmp_path), 'data', 'logs', 'predictions.jsonl')
    assert os.path.exists(logf)  # 预测留痕


def test_predict_rule_fallback_without_model(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    pf.ingest(src)
    pf.MODEL_DIR = os.path.join(str(tmp_path), 'models_none')
    pf.REG = os.path.join(pf.MODEL_DIR, 'registry.json')
    hi = pf.predict([70.0, 80.0, 85.0, 88.0, 90.0, 93.0, 95.0, 99.0], log=False)
    lo = pf.predict([60.0] * 8, log=False)
    assert hi['mode'] == 'rule_fallback' and hi['pred'] == 1
    assert lo['pred'] == 0


def test_fastapi_endpoints(tmp_path, monkeypatch):
    src = _seed_source(tmp_path, monkeypatch)
    pf.ingest(src)
    pf.MODEL_DIR = os.path.join(str(tmp_path), 'models')
    pf.REG = os.path.join(pf.MODEL_DIR, 'registry.json')
    pf.train()
    from fastapi.testclient import TestClient
    c = TestClient(pf.create_app())
    assert c.get('/health').json()['readings'] == 40
    kpis = c.get('/kpis').json()
    assert kpis and {'device_id', 'samples', 'avg', 'peak'} <= set(kpis[0])
    f = c.get('/features', params={'device_id': 'HAN-DIAN-01'}).json()
    assert f['windows'] == 33
    pr = c.post('/predict', params={'window': '70,71,72,73,74,75,76,77'})
    assert pr.status_code == 200
    assert c.post('/predict', params={'window': 'bad,input'}).status_code == 400
    assert c.get('/model').json().get('version') == 'v1'


def test_ingest_seed_fallback(tmp_path, monkeypatch):
    """跨册源库缺失时自动初始化本地 seed_datacore.sqlite3 并完成接入。"""
    missing_cfg = os.path.join(str(tmp_path), 'source_db_path.txt')
    with open(missing_cfg, 'w', encoding='utf-8') as fh:
        fh.write('../../../nonexistent/datacore.sqlite3\n')
    seed_db = os.path.join(str(tmp_path), 'data', 'seed_datacore.sqlite3')
    monkeypatch.setattr(pf, 'SRC_DB', missing_cfg)
    monkeypatch.setattr(pf, 'SEED_DB', seed_db)
    monkeypatch.setattr(pf, 'PDB', os.path.join(str(tmp_path), 'data', 'platform.sqlite3'))
    r = pf.ingest()
    assert os.path.exists(seed_db)
    assert r['accepted'] == 120 and r['quarantined'] == 2


def test_load_latest_semantic_version_order(tmp_path, monkeypatch):
    """版本号按数字解析，确保 v10 排在 v9 之后而不是字典序被 v9 覆盖。"""
    model_dir = os.path.join(str(tmp_path), 'models')
    reg_path = os.path.join(model_dir, 'registry.json')
    monkeypatch.setattr(pf, 'MODEL_DIR', model_dir)
    monkeypatch.setattr(pf, 'REG', reg_path)
    pf.train('rf_v1')
    with open(reg_path, encoding='utf-8') as fh:
        reg = json.load(fh)
    base_entry = dict(reg['v1'])
    for k in ('v2', 'v9', 'v10'):
        reg[k] = dict(base_entry, tag=k)
    with open(reg_path, 'w', encoding='utf-8') as fh:
        json.dump(reg, fh)
    _, meta = pf._load_latest()
    assert meta is not None and meta['version'] == 'v10'
