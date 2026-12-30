# Nodea-ACGT

MoonBit 实现的 Nodea-IR 基础解释器——声明式契约 + 证据判定（omega-corpus/v0.1），
面向 2026-01 卫星参赛节点的 ACGT 编程语言运行时基座。

> 语法真源：Nodea/SYNTAX（快照 `syntax-snapshot-20261229`）｜NIR-A 文本语法：`SYNTAX/SYNTAX.md`（`.nir`，LLVM-IR 风格）
> 设计参考：`_archived/`（UNIFIED_SPEC v1.0-frozen + DESIGN v0.2）｜IR 实现以 Nodea 语法为准

## 端到端演示链

```
demo.nir ──装配──▶ Frame[6] ──栈机执行──▶ 判定记录 ──▶ omega-corpus/v0.1 语料
             │（两遍装配：                     │                    │
             │  标签→帧下标）                  │                    ▼
             └────────────────────────────────┘        omega_spec_create 落库
                                                              │
反向链：specs 表语料 ──▶ consume_omega ──▶ Machine 判定记录 ◀──┘
```

## 快速开始

```bash
moon build --target js
node _build/js/debug/build/cmd/cli/cli.js run examples/demo.nir      # 装配+执行
node _build/js/debug/build/cmd/cli/cli.js omega examples/demo.nir acgt-demo  # omega 语料
```

测试：`moon test --target js`（21/21 全绿，Node.js ≥ 24）

## 组件

| 模块 | 说明 |
|---|---|
| `src/frame.mbt` | UInt64 帧编解码（72-bit 帧 = 6 opcode + 2 label + 64 main）|
| `src/interp.mbt` | 栈机 + 全 64 槽 dispatch + omega Verdict 记录 |
| `src/verify_opcodes.mbt` | 0x3E VERIFY 子码族（11 子码：契约四式/量词/判定五态/预算降级）+ 谓词筛选域 + omega 反向链消费 |
| `src/assembler.mbt` | `.nir` 两遍装配器（标签→帧下标、双标签分支 br.eq、子码编码）|
| `cmd/cli/` | 可执行包：`run` / `omega` 子命令 |

## omega 双向闭环（参赛集成演示主线）

1. **正向**：`run_source_omega` 装配执行 → omega JSON → fist-mbt `omega_spec_create` 落库
2. **门禁链**：`[omega:required]` 任务 → spec 审核（author 不可自审、审核者须 Verifier 角色）→ 执行 → 成果复验 → 验收
3. **反向**：specs 表语料 → `consume_omega` → 解释器判定记录挂载

## 开发记录

三件套持续开发（fist-mbt 任务闭环 ×10 + moon-acceptance 契约判定 + sigma-plan 计划验证），
详见 `docs/`（指令集完整设计、形式化验证映射草案 v0.2）与 `research/`（设计调研四篇）。
