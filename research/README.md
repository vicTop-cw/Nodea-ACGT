---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 9f2a11add43fbf12a546606fb2b962ab_f5444de2c9ce11f196f9525400248c00
    ReservedCode1: 9GPgIsv5376kvLeH3W9eFyzSBrIqBNnF02nXdkQzKvHZAGiz+eQg2vBP67eFRudDkXWDHJUqv2Hn4x1WpSVtdAHW19CMtTRYsRCtGtKKHZiDzQ3GS7OBhw9Z2PQ/Qj2eiPZnzlV9NRbOFnk0AbP+KIiCbgvnnAlUCGRQ2/SPToRDsoBfXJ8v2aljdNM=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 9f2a11add43fbf12a546606fb2b962ab_f5444de2c9ce11f196f9525400248c00
    ReservedCode2: 9GPgIsv5376kvLeH3W9eFyzSBrIqBNnF02nXdkQzKvHZAGiz+eQg2vBP67eFRudDkXWDHJUqv2Hn4x1WpSVtdAHW19CMtTRYsRCtGtKKHZiDzQ3GS7OBhw9Z2PQ/Qj2eiPZnzlV9NRbOFnk0AbP+KIiCbgvnnAlUCGRQ2/SPToRDsoBfXJ8v2aljdNM=
---

# Nodea-ATGC 调研文件夹

> 调研日期：2026-10-17
> 目的：为 Nodea-ATGC 节点语言设计提供外部参照与本地资产结合依据
> 主设计稿：[DESIGN.md](../DESIGN.md)（Nodea-ATGC v0.1）
> 调研范围：四进制与多值计算、DNA/ATGC 编程语言、本地项目（sigma-nodea / fist-evidence / fist-mbt-atgc）

---

## 文件清单

| 文件 | 内容 | 类型 |
|------|------|------|
| [01-四进制与多值计算.md](01-四进制与多值计算.md) | 四进制数系、多值逻辑历史、四进制计算机、现代应用（PAM-4/GDDR6X/QSD） | 外部调研 |
| [02-DNA与ATGC编程语言调研.md](02-DNA与ATGC编程语言调研.md) | DNA/ATGC 主题编程语言全景：Helix、Deoxyribose、Genetic Computer、BioLogics、CodonCanvas、Cello、Strand Displacement、DNA#、DNARP 等 | 外部调研 |
| [03-本地项目结合分析.md](03-本地项目结合分析.md) | 以 Nodea-ATGC 为主，sigma-nodea（结构门禁）为辅，结合 fist-evidence（证据链）与 FIST-Mbt/atgc（最小实现先例）的四方结合分析 | 本地调研 |
| [04-设计启示与对照.md](04-设计启示与对照.md) | 外部调研成果与 DESIGN.md 逐章对照，可直接吸收的设计启示清单 | 综合 |

---

## 阅读建议

1. 先读 [01](01-四进制与多值计算.md) 与 [02](02-DNA与ATGC编程语言调研.md)：建立外部参照系——四进制不是新发明，DNA 主题语言已有十余种，各有取舍
2. 再读 [03](03-本地项目结合分析.md)：本地已有资产（sigma-nodea 门禁、atgc v2 rc 对偶重排、fist-evidence 验收纪律）可直接支撑 DESIGN.md 开放问题落地
3. 最后读 [04](04-设计启示与对照.md)：按章节给出"外部借鉴 + 本地落地"的具体建议，供 DESIGN.md 下一修订采用

---

## 结论速览

- **四进制有历史先例**：Setun 三进制、ILLIAC II 四进制浮点、DFS IV/V、2B1Q、PAM-4、GDDR6X 证明非二进制基数可行；ATGC 映射（A↔T、C↔G 互补 = 0↔3、1↔2）是公认编码方案
- **DNA 主题语言已有生态**：esolang 类（Helix/Deoxyribose/Genetic Computer）与合成生物学类（Cello/Strand Displacement/DNA#）两条路线，Nodea-ATGC 的 72 位定长节点 + 生成物自举在两者之间是差异化定位
- **本地资产可解 DESIGN.md 开放问题**：Q1（rc 对偶重排）已被 atgc v2 决策落地；Q3（立即数扩展）有语境二分先例；验证纪律有 fist-evidence 三实验背书
*（内容由AI生成，仅供参考）*
