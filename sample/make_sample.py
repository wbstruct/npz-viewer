# -*- coding: utf-8 -*-
"""生成示例 npz：10 列 A-J，量级差异大，仅用于展示查看器功能。
数据全部为随机生成。运行：python make_sample.py
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
N = 5000
rng = np.random.default_rng(20261206)

t = np.linspace(0, 1, N)
noise = lambda s: rng.normal(0, s, N)

# 10 列，字母列名，量级从 1e-3 到 1e6
data = {
    "A": t,                                   # 0..1
    "B": 2 * t + 0.1 * noise(1),              # 线性
    "C": t ** 2 + 0.02 * noise(1),            # 二次
    "D": 1e-3 * (1 + t + 0.1 * noise(1)),     # 毫量级
    "E": 1e3 * (1 + 2 * t + noise(1)),        # 千量级
    "F": 1e6 * (0.5 + t + 0.2 * noise(1)),    # 百万量级
    "G": np.sin(4 * np.pi * t) + 0.1 * noise(1),  # 周期
    "H": rng.uniform(-5, 5, N),               # 均匀噪声
    "I": np.exp(3 * t) + 0.05 * noise(1),     # 指数
    "J": rng.integers(0, 10, N).astype(float),    # 离散
}

out = os.path.join(HERE, "sample_data.npz")
np.savez(out, **data)
print("已生成", out, "列:", list(data), "行数:", N)
