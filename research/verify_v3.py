"""三联体密码子 + 中心法则设计的数学验证
6 bit = [碱基1][碱基2][碱基3]，每碱基 2 bit
碱基: A=00 T=01 G=10 C=11
互补: A↔T (00↔01), G↔C (10↔11) = 翻转 bit0
互逆对偶 = 碱基3 互补，碱基1/2 不变
"""

BASE = {0b00: "A", 0b01: "T", 0b10: "G", 0b11: "C"}

def base_complement(b):  # 碱基互补: A↔T, G↔C = 翻转 bit0
    return b ^ 0b01

# 验证互补是对合
for b in BASE:
    assert base_complement(base_complement(b)) == b
print("[1] base complement is involution: OK")
# 验证互补对
pairs = [(0b00, 0b01), (0b10, 0b11)]  # A↔T, G↔C
for a, b in pairs:
    assert base_complement(a) == b and base_complement(b) == a
print("[2] base complement pairs A↔T, G↔C: OK")

def codon(b1, b2, b3):  # 三联体→6bit
    return (b1 << 4) | (b2 << 2) | b3

def codon_inverse(c):  # 碱基3 互补
    b1 = (c >> 4) & 0b11
    b2 = (c >> 2) & 0b11
    b3 = c & 0b11
    return codon(b1, b2, base_complement(b3))

# 3. 64 码全覆盖
all_codons = [codon(b1, b2, b3) for b1 in range(4) for b2 in range(4) for b3 in range(4)]
assert len(all_codons) == 64 and set(all_codons) == set(range(64))
print("[3] 64 codons full coverage: OK")

# 4. 互逆对偶是对合
assert all(codon_inverse(codon_inverse(c)) == c for c in range(64))
print("[4] codon inverse is involution: OK")

# 5. 32 对互补对全覆盖，每码有唯一对偶
seen = set()
pair_count = 0
for c in range(64):
    if c in seen:
        continue
    inv = codon_inverse(c)
    assert inv != c, f"codon {c} is self-inverse (no fixed point expected)"
    seen.add(c)
    seen.add(inv)
    pair_count += 1
assert pair_count == 32
print(f"[5] 32 inverse pairs cover all 64 codons, no fixed point: OK")

# 6. 按中心法则四阶段分类
stages = {"A": "复制", "T": "转录", "G": "翻译", "C": "调控"}
print("\n=== 中心法则四阶段 × 4 子类 × 2 互补对 ===")
for b1 in range(4):
    stage = BASE[b1]
    print(f"\n--- {stage} 类 ({stages[stage]}) ---")
    for b2 in range(4):
        sub = BASE[b2]
        # 2 对互补对
        pair1 = (codon(b1, b2, 0b00), codon(b1, b2, 0b01))  # A↔T
        pair2 = (codon(b1, b2, 0b10), codon(b1, b2, 0b11))  # G↔C
        print(f"  {stage}.{sub}: {pair1[0]:06b}↔{pair1[1]:06b} (A↔T)  {pair2[0]:06b}↔{pair2[1]:06b} (G↔C)")

# 7. 简并性示例: 同一子类的 4 变体可部分同义
print("\n=== 简并性示例 (A.G 算术复制子类) ===")
b1, b2 = 0b00, 0b10  # A.G
variants = [codon(b1, b2, b3) for b3 in range(4)]
print(f"  A.G.A={variants[0]:06b} A.G.T={variants[1]:06b} A.G.G={variants[2]:06b} A.G.C={variants[3]:06b}")
print(f"  互补对: A.G.A↔A.G.T ({variants[0]:06b}↔{variants[1]:06b}), A.G.G↔A.G.C ({variants[2]:06b}↔{variants[3]:06b})")
print(f"  简并: A.G.G/A.G.C 可同义指向 A.G.A (ADD), 容错第三位突变")

print("\n=== 三联体密码子 + 中心法则设计数学验证通过 ===")
