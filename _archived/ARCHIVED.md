# Nodea-ACGT（原 Nodea-ATGC）· 归档参考仓

> **归档定位（2026-12-29 owner 指令）**：本仓自即日起**归档作为设计参考**，不再作为活跃开发主仓。
>
> - **项目名**：Nodea-ACGT（原 Nodea-ATGC，`moonbit.toml` 包名已改 `nodea-acgt`）
> - **IR 指令集真源**：`docs/NIR-A指令集详表.md`（快照，来自 Nodea 语法侧 29-NIR-A，54 个操作码全族）；
>   ⚠️ Nodea 语法已再更新（**新增形式化验证语法**），语法活真源 = `Nodea/SYNTAX/SYNTAX.md`
>   —— IR 指令完善以 SYNTAX.md 增量为准，快照仅供对照
> - **形式化验证 → NIR-A 映射草案**：`docs/formal-verify-mapping-draft.md`
>   （v0.1：0x3E VERIFY 扩展位 + 11 条子码，待定项 4 条）
> - **差异裁定**：本仓 `SPECS_v1.1_archive.md` / `UNIFIED_SPEC.md` 的操作码面（仅 13 个）
>   与 Nodea 语法侧不一致，**一律以 Nodea 语法为准**；IR 指令完善以 SYNTAX.md + NIR-A 详表推进
> - 本仓价值：72-bit 帧格式 / 节点结构 / 内存-纤程-异常模型的设计背景与历史规格（v1.0-frozen）
>
> 后续 Nodea → Nodea-IR 的翻译实现与 IR 解释器开发在 Nodea 语法侧主导下进行。
