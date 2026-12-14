#!/usr/bin/env python
"""一键流水线：接入(含质量门禁)→训练/注册→样例预测→KPI（--serve 启动 API）。"""
import sys
import i40_platform as pf

if __name__ == '__main__':
    if '--serve' in sys.argv:
        import uvicorn
        uvicorn.run('i40_platform:create_app', host='127.0.0.1', port=8700, factory=True)
    else:
        print('[1/3] 接入+质量门禁 …', pf.ingest())
        print('[2/3] 训练+注册 …', pf.train())
        print('[3/3] 样例预测 …', pf.predict([74.0, 75.2, 76.1, 77.0, 78.3, 79.1, 80.4, 82.0]))
