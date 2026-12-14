#!/usr/bin/env python
"""Streamlit KPI 驾驶舱：streamlit run dashboard.py"""
import sqlite3, os
import pandas as pd
import streamlit as st

st.set_page_config(page_title='YD-I4.0 驾驶舱', layout='wide')
st.title('雅迪基地工业4.0平台 · 总装线驾驶舱')
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'platform.sqlite3')
@st.cache_data(ttl=10)
def load():
    conn = sqlite3.connect(DB)
    df = pd.read_sql('SELECT device_id, workshop, value, device_ts FROM readings ORDER BY device_ts', conn)
    conn.close()
    return df
df = load()
if df.empty:
    st.warning('平台库为空：先在上册 capstone_yd_datacore 跑 run.py，再在本平台 run.py 接入。')
    st.stop()
st.metric('接入点位', df.device_id.nunique(), '采样 %d 条' % len(df))
c1, c2 = st.columns(2)
with c1:
    st.line_chart(df.pivot_table(index='device_ts', columns='device_id', values='value'))
with c2:
    st.bar_chart(df.groupby('device_id').value.max().rename('峰值温度'))
st.dataframe(df.groupby('device_id').value.agg(['count', 'mean', 'max']).round(2))
