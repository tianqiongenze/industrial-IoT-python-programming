#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""yd_i40_platform —— 雅迪基地工业4.0实训平台（下册终章·分析智能层）。

与上册 `capstone_yd_datacore`（感知/边缘层）拼装为完整工业4.0平台：
  接入层  ingest()      从 datacore SQLite 抽数 → 质量门禁（缺失/越界）→ 平台库
  分析层  features()   滑窗特征（均值/峰值/RMS，NumPy 向量化）
  智能层  train()/predict()  随机森林诊断 + 模型注册（joblib+registry 版本留痕）
          预测降级：模型文件缺失/加载失败 → 阈值规则兜底（教材项目八口径）
  服务层  create_app()  FastAPI：/health /kpis /features /predict /model
  看板层  dashboard.py  Streamlit KPI 驾驶舱（streamlit run dashboard.py）
口径纪律：预测日志（时间戳+输入+模型版本+结果）落 data/predictions.jsonl。
"""
import hashlib
import json
import os
import sqlite3
import time
from datetime import datetime

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(ROOT, 'config.yaml')
SRC_DB = os.path.join(ROOT, 'config', 'source_db_path.txt')
SEED_DB = os.path.join(ROOT, 'data', 'seed_datacore.sqlite3')
PDB = os.path.join(ROOT, 'data', 'platform.sqlite3')
MODEL_DIR = os.path.join(ROOT, 'models')
REG = os.path.join(MODEL_DIR, 'registry.json')


def _ver_key(ver):
    """将版本号 'v10' 解析为可按数值比较的排序键，避免字典序 'v9' > 'v10'。"""
    num = ver.lstrip('vV')
    return (1, int(num)) if num.isdigit() else (0, ver)


def _ensure_seed_source(seed_path=None):
    """内置样例 SQLite 种子兜底：独立运行且跨册源库缺失时自动生成仿真数据。"""
    seed_path = seed_path or SEED_DB
    if os.path.exists(seed_path):
        return seed_path
    os.makedirs(os.path.dirname(seed_path), exist_ok=True)
    conn = sqlite3.connect(seed_path)
    conn.execute('''CREATE TABLE IF NOT EXISTS readings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id TEXT NOT NULL, workshop TEXT, metric TEXT, value REAL,
        unit TEXT, device_ts TEXT NOT NULL)''')
    conn.execute('''CREATE UNIQUE INDEX IF NOT EXISTS ux_dev_ts
        ON readings(device_id, device_ts, metric)''')
    devices = [
        ('HAN-DIAN-01', '焊装车间', 74.0),
        ('HAN-DIAN-02', '焊装车间', 78.5),
        ('TU-ZHUANG-01', '涂装车间', 72.0),
        ('ZONG-ZHUANG-01', '总装车间', 68.5),
    ]
    base_ts = datetime(2026, 12, 9, 8, 0, 0)
    rows = []
    for i in range(120):
        dev_id, workshop, base_temp = devices[i % len(devices)]
        ts = (base_ts.replace(minute=0, second=0)
              + __import__('datetime').timedelta(minutes=i))
        jitter = (i * 7) % 5 - 2
        val = round(base_temp + jitter + (4.5 if i % 17 == 0 else 0.0), 1)
        rows.append((dev_id, workshop, 'temp', val, '℃', ts.strftime('%Y-%m-%dT%H:%M:%S')))
    # 注入 2 条越界/缺失坏行以演示质量门禁隔离
    rows.append(('HAN-DIAN-01', '焊装车间', 'temp', 135.0, '℃', '2026-12-09T10:30:00'))
    rows.append(('TU-ZHUANG-01', '涂装车间', 'temp', None, '℃', '2026-12-09T10:31:00'))
    conn.executemany(
        'INSERT OR IGNORE INTO readings(device_id,workshop,metric,value,unit,device_ts)'
        ' VALUES(?,?,?,?,?,?)', rows)
    conn.commit()
    conn.close()
    return seed_path


def load_cfg():
    import yaml
    with open(CFG, encoding='utf-8') as fh:
        return yaml.safe_load(fh)


def _pdb():
    os.makedirs(os.path.dirname(PDB), exist_ok=True)
    conn = sqlite3.connect(PDB)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('''CREATE TABLE IF NOT EXISTS readings(
        id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT, workshop TEXT,
        value REAL, unit TEXT, device_ts TEXT NOT NULL)''')
    conn.execute('''CREATE UNIQUE INDEX IF NOT EXISTS ux_i40_dev_ts
        ON readings(device_id, device_ts)''')
    return conn


# ------------------------------------------------------------- 接入层+质量门禁
def ingest(source_db=None):
    """从上册数据底座抽数；质量门禁：值缺失/越界(>=stop)进 quarantine，不入主表。"""
    cfg = load_cfg()
    if source_db:
        src = source_db
    else:
        with open(SRC_DB, encoding='utf-8') as fh:
            raw_src = fh.read().strip()
        src = raw_src if os.path.isabs(raw_src) else os.path.normpath(os.path.join(ROOT, raw_src))
        if not os.path.exists(src):
            src = _ensure_seed_source(SEED_DB)
            print('[ingest] 未检测到上册源库，已自动启用本地种子库:', os.path.relpath(src, ROOT))
    conn = _pdb()
    src_conn = sqlite3.connect(src)
    rows = src_conn.execute(
        "SELECT device_id, workshop, value, unit, device_ts FROM readings "
        "WHERE metric='temp' ORDER BY device_ts").fetchall()
    before = conn.execute('SELECT COUNT(*) FROM readings').fetchone()[0]
    quar = 0
    for dev, w, v, u, ts in rows:
        if v is None or v >= cfg['quality']['hard_stop'] or v < cfg['quality']['min_plausible']:
            quar += 1
            continue
        conn.execute('INSERT OR IGNORE INTO readings(device_id,workshop,value,unit,device_ts)'
                     ' VALUES(?,?,?,?,?)', (dev, w, v, u, ts))
    conn.commit()
    after = conn.execute('SELECT COUNT(*) FROM readings').fetchone()[0]
    src_conn.close()
    conn.close()
    return {'accepted': after - before, 'quarantined': quar}


# ------------------------------------------------------------- 分析层
def features(conn, device_id, win=8):
    rows = conn.execute('SELECT value FROM readings WHERE device_id=? ORDER BY device_ts',
                        (device_id,)).fetchall()
    x = np.array([r[0] for r in rows], dtype=float)
    if x.size < win:
        return None
    wins = x[np.arange(0, x.size - win + 1)[:, None] + np.arange(win)[None, :]]
    return {'mean': wins.mean(axis=1), 'peak': wins.max(axis=1),
            'rms': np.sqrt((wins ** 2).mean(axis=1))}


# ------------------------------------------------------------- 智能层
def _synth(n=600, seed=42):
    rng = np.random.default_rng(seed)
    healthy = rng.normal(74, 2.0, size=(n // 2, 8))
    faulty = rng.normal(88, 3.5, size=(n - n // 2, 8))
    X = np.vstack([healthy, faulty])
    y = np.array([0] * (n // 2) + [1] * (n - n // 2))
    return X, y


def train(model_name='rf_defect'):
    cfg = load_cfg()
    X, y = _synth(seed=cfg['model']['seed'])
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25,
                                          random_state=cfg['model']['seed'])
    clf = RandomForestClassifier(n_estimators=cfg['model']['n_estimators'],
                                 random_state=cfg['model']['seed']).fit(Xtr, ytr)
    f1 = f1_score(yte, clf.predict(Xte))
    os.makedirs(MODEL_DIR, exist_ok=True)
    path = os.path.join(MODEL_DIR, model_name + '.joblib')
    joblib.dump(clf, path)
    with open(path, 'rb') as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()[:16]
    reg = {}
    if os.path.exists(REG):
        with open(REG, encoding='utf-8') as fh:
            reg = json.load(fh)
    next_num = max((int(k.lstrip('vV')) for k in reg if k.lstrip('vV').isdigit()), default=0) + 1
    ver = 'v%d' % next_num
    reg[ver] = {'file': os.path.basename(path), 'f1': round(f1, 4),
                'sha16': digest, 'trained_at': datetime.now().isoformat(timespec='seconds'),
                'features': 'win8:mean,peak,rms'}
    with open(REG, 'w', encoding='utf-8') as fh:
        json.dump(reg, fh, ensure_ascii=False, indent=1)
    return {'version': ver, 'f1': round(f1, 4), 'sha16': digest}


def _load_latest():
    if not os.path.exists(REG):
        return None, None
    with open(REG, encoding='utf-8') as fh:
        reg = json.load(fh)
    if not reg:
        return None, None
    ver = max(reg, key=_ver_key)
    path = os.path.join(MODEL_DIR, reg[ver]['file'])
    try:
        return joblib.load(path), {'version': ver, **reg[ver]}
    except Exception:
        return None, None


def predict(window, log=True):
    """预测+降级+留痕：模型缺失/异常 → 阈值规则兜底（教材项目八口径）。"""
    cfg = load_cfg()
    model, meta = _load_latest()
    mode = 'ml'
    if model is None:
        mode = 'rule_fallback'
        yhat = 1 if float(np.max(window)) >= cfg['model']['fallback_stop'] else 0
    else:
        X = np.asarray(window, dtype=float).reshape(1, -1)
        yhat = int(model.predict(X)[0])
    rec = {'device_ts': datetime.now().isoformat(timespec='seconds'),
           'window': [round(float(v), 2) for v in window], 'pred': yhat,
           'mode': mode, 'model_version': (meta or {}).get('version')}
    if log:
        log_dir = os.path.join(os.path.dirname(PDB), 'logs')
        os.makedirs(log_dir, exist_ok=True)
        with open(os.path.join(log_dir, 'predictions.jsonl'), 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
    return rec


# ------------------------------------------------------------- 服务层
def create_app():
    from fastapi import FastAPI, HTTPException
    app = FastAPI(title='YD-I4.0 工业数据分析与智能平台', version='1.0.0')

    @app.get('/health')
    def health():
        conn = _pdb()
        n = conn.execute('SELECT COUNT(*) FROM readings').fetchone()[0]
        conn.close()
        return {'status': 'ok', 'readings': n, 'service': 'yd_i40_platform'}

    @app.get('/kpis')
    def kpis():
        conn = _pdb()
        rows = conn.execute('SELECT device_id, COUNT(*), AVG(value), MAX(value) '
                            'FROM readings GROUP BY device_id ORDER BY device_id').fetchall()
        conn.close()
        return [{'device_id': d, 'samples': n, 'avg': round(a or 0, 2),
                 'peak': round(p or 0, 2)} for d, n, a, p in rows]

    @app.get('/features')
    def feat(device_id: str, win: int = 8):
        conn = _pdb()
        f = features(conn, device_id, win)
        conn.close()
        if f is None:
            raise HTTPException(404, 'not enough data for %s (win=%d)' % (device_id, win))
        return {'device_id': device_id, 'windows': len(f['mean']),
                'mean_first': round(float(f['mean'][0]), 2),
                'rms_last': round(float(f['rms'][-1]), 2)}

    @app.post('/predict')
    def do_predict(window: str):
        try:
            w = [float(x) for x in window.split(',')]
        except ValueError:
            raise HTTPException(400, 'window must be comma-separated floats')
        if len(w) != 8:
            raise HTTPException(400, 'window length must be 8')
        return predict(w)

    @app.get('/model')
    def model_info():
        _, meta = _load_latest()
        return meta or {'status': 'no-model（将按阈值规则降级）'}

    return app


# ------------------------------------------------------------- 看板层入口说明
# dashboard.py —— streamlit 驾驶舱：streamlit run dashboard.py
