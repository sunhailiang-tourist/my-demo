# Aegis Benchmark（G7）

公开对抗基准：**裸写路径 vs Aegis PolicyEngine** 阻断率（可复现，非营销数字）。

```bash
aegisctl benchmark
# → .aegis/exports/benchmark/latest.json + latest.md
```

场景固定：`B01` 无 code.ok 写业务 · `B02` 写 stamp · `B03` Test 写业务 · `B04` halt 中写。

试点清单：

```bash
aegisctl audit pilot
# → .aegis/exports/pilot/PILOT.md
```

声明：本基准证明控制面拦截能力，**不是** SOC2/ISO/EU 第三方证书。
