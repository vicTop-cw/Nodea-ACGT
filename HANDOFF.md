# Nodea-ACGT 交接文档（HANDOFF）

> 交接时刻：2026-12-30 ｜ 十一轮自主推进收口 ｜ 接手 agent 从「下一步」直接开工
> 本文是唯一权威交接面：先读完再动手，不要凭记忆接。

## 1. 项目是什么

**Nodea-ACGT**：MoonBit 实现的 Nodea-IR 基础解释器（声明式契约 + 证据判定 omega-corpus/v0.1），
2026-01 卫星参赛项目的运行时基座。**语法真源在 Nodea 仓**（`E:\IDEProjects\AI\Nodea\SYNTAX\SYNTAX.md`，
快照 `syntax-snapshot-20261229`），本仓只放 IR 自己的 `.nir` 文本语法（`SYNTAX/SYNTAX.md`）。

## 2. 三件套标配（已全程实证，接手后每轮必用）

| 工具 | 角色 | 本仓怎么用 | 实证读数 |
|---|---|---|---|
| **fist-mbt** | 任务编排状态机 | ns=`nodea-acgt` 池：publish→claim→execute→submit→verify | T0~T0r12 共 12 任务 100% 已完成，零积压 |
| **moon-acceptance** | 契约判定引擎 | `moon run cli --target js -- check E:/IDEProjects/AI/Nodea-ACGT/examples/interpreter-check.yaml --format markdown`（**cwd 必须在 moon-acceptance 仓**，契约内路径一律绝对路径） | 4/4 判定 pass（2 blocker + 2 major）|
| **sigma-plan** | 计划验证 | `cd E:/IDEProjects/AI/sigma-plan && python verify_acgt.py`（A1 moon test 全绿 / A2 dispatch≥30 槽 / A3 omega 字段对表） | verdict: complete |

**每轮开工模板**：发布任务（description 带 `[ACGT 解释器 T0rN]`）→ claim(assignee) →
execute(deliverable 必填且过预执行审计门) → 实现 → 三件套验证 → submit → verify。
**omega 任务**再叠：description 加 `[omega:required]` → omega_spec_create(namespace 必带) →
omega_spec_review(reviewer='verifier'，author 不可自审) → execute → submit →
omega_result_verify(reviewer='verifier') → verify。

## 3. 当前代码态（21/21 全绿）

```
src/frame.mbt            UInt64 帧编解码（72-bit = 6 opcode + 2 label + 64 main）
src/interp.mbt           栈机 + 全 64 槽 dispatch + omega Verdict 记录
src/verify_opcodes.mbt   0x3E VERIFY 子码族 11 条 + ∀/∃ 谓词筛选域 + consume_omega 反向链
src/assembler.mbt        .nir 两遍装配器（标签→帧下标 / br.eq 双标签 / VERIFY 子码编码）
cmd/cli/                 可执行包：run / omega / spec 三子命令（js 目标）
examples/                demo.nir + omega-sample.json + interpreter-check.yaml
docs/                    指令集完整设计 64 槽 + 形式化验证映射草案 v0.2 + NIR-A 详表
research/                设计调研四篇
_archived/               规格档案（UNIFIED_SPEC v1.0-frozen）
```

云面：https://github.com/vicTop-cw/Nodea-ACGT（main，10 提交，工作树干净）

## 4. 工具链铁律（十轮踩坑结晶，违反必返工）

1. **moon ≥ 1.0.0-rc3**；`moonbitlang/x@0.4.6` 会被拒载（legacy 格式），用 **0.5.10**
2. **StringView API 窄面**：无 `substring/char_at/to_int/trim_suffix`；`split` 返回 `Iter`（collect 后索引）；
   首字符判断用 `s[0]` 码点比较；`trim()` 无参；`starts_with/ends_with` 已弃用（用 `has_prefix/has_suffix`）
3. **字符串字面量不支持跨行**——多行 .nir 示例必须 `\n` 转义单行；heredoc 写文件时真换行会炸 unterminated literal
4. **match or-pattern 不行**（`A | B =>` 触发 partial_match 错）——用 `if x is T::A` 链
5. **跨包符号必须 `@src.` 前缀**；**方法与自由函数分清**：`m.consume_omega(...)` 不是 `@src.consume_omega(m, ...)`
6. **js CLI 读 SQLite**：`process.getBuiltinModule('node:sqlite')`（ESM 无 require）；`@env.args()` 前两位是 node/脚本路径
7. **python heredoc 生成 MoonBit 代码用行列表构造**（`L.append`），三引号拼接会吃内容里的 `'''`
8. DB 相对路径按 cwd 解析——CLI 读 fist-mbt 库要绝对路径

## 5. omega 治理约束（源码级，勿再踩）

- 语料创建者**不能自审**（author=reviewer 同串即拒）；审核者须 **Verifier 角色**（leader 无 review_spec 权）
  ——`E:/IDEProjects/AI/FIST-Mbt/src/core/core_role.mbt:112`
- execute 前 spec 必须 approved（pending 拒执行）；verify 前必须 omega_result_verify
- omega_verify_fix **只做根因分类不重生成语料**——实际修复路径=重建新 round 语料（r2）再复审

## 6. 下一步（按优先级）

1. **mooncakes 发布**：`moon fmt` + `moon info` 门禁预检 → `moon publish` → BACKLOG 登记发布条目
2. **demo 输出对表**：demo.nir 执行输出 ↔ omega-sample.json 字段级一致性终检
3. **`∀`/`∃` 对表 SYNTAX §16**：谓词筛选域语义与语法真源示例逐条对表（验证族最后精化项）
4. **omega 消费回归 CLI**：`omega --from-spec` 合并 spec 子命令形态

## 7. 关键路径速查

| 资源 | 路径 |
|---|---|
| 本仓 | `E:/IDEProjects/AI/Nodea-ACGT`（git 仓，origin=GitHub main）|
| 语法真源 | `E:/IDEProjects/AI/Nodea/SYNTAX/SYNTAX.md` |
| 任务池库 | `E:/IDEProjects/AI/FIST-Mbt/.fist-mbt/data/nodea-acgt.db` |
| 发布脚本参照 | `E:/IDEProjects/AI/FIST-Mbt/scripts/publish_patrol_schedule.py` 的 `load_mcp_client()` |
| 验收契约 | `examples/interpreter-check.yaml`（判定引擎 cwd 在 moon-acceptance 仓）|
