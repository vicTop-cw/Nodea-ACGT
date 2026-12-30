def rc(c):
    b = [(c >> i) & 1 for i in range(6)]
    return (1-b[0])<<5 | (1-b[1])<<4 | (1-b[2])<<3 | (1-b[3])<<2 | (1-b[4])<<1 | (1-b[5])

# 新操作码分配: (码, 助记符, 类别)  类别: inv=强互逆, self=自逆, non=非互逆
OPS = [
    (0b000000, "PUSH", "inv"), (0b000001, "DUP", "non"), (0b000010, "LOAD_IMM", "non"),
    (0b000011, "LOAD_MEM", "inv"), (0b000100, "COPY", "inv"), (0b000101, "CLEAR", "inv"),
    (0b000110, "ADD", "inv"), (0b000111, "NOT", "self"), (0b001000, "MUL", "inv"),
    (0b001001, "INC", "inv"), (0b001010, "MOD", "non"), (0b001011, "SWAP", "self"),
    (0b001100, "AND", "non"), (0b001101, "SHL", "inv"), (0b001110, "ROL", "inv"),
    (0b001111, "STORE_MEM", "inv"), (0b010000, "JUMP", "non"), (0b010001, "JUMP_IF_ZERO", "non"),
    (0b010010, "JUMP_IF_POS", "non"), (0b010011, "SHR", "inv"), (0b010100, "RETURN", "non"),
    (0b010101, "NOP", "self"), (0b010110, "APPEND", "non"), (0b010111, "FILL", "inv"),
    (0b011000, "READ", "inv"), (0b011001, "XOR", "self"), (0b011010, "LEN", "non"),
    (0b011011, "DEC", "inv"), (0b011100, "COMMIT", "non"), (0b011101, "JUMP_IF_NEG", "non"),
    (0b011110, "FUTURE_CREATE", "inv"), (0b011111, "DROP", "non"), (0b100000, "FUTURE_READY", "non"),
    (0b100001, "FUTURE_CANCEL", "inv"), (0b100010, "AWAIT", "non"), (0b100011, "ROR", "inv"),
    (0b100100, "THEN", "non"), (0b100101, "SEEK", "non"), (0b100110, "CMP4", "self"),
    (0b100111, "SUB", "inv"), (0b101000, "ALLOC", "inv"), (0b101001, "HALT", "non"),
    (0b101010, "NEG", "self"), (0b101011, "OVER", "non"), (0b101100, "SNAPSHOT", "inv"),
    (0b101101, "CALL", "non"), (0b101110, "YIELD", "non"), (0b101111, "DISCARD", "non"),
    (0b110000, "TRY", "non"), (0b110001, "MOVE", "non"), (0b110010, "ROLLBACK", "inv"),
    (0b110011, "OR", "non"), (0b110100, "CAST", "self"), (0b110101, "BRANCH4", "non"),
    (0b110110, "CATCH", "non"), (0b110111, "DELETE", "inv"), (0b111000, "JOIN", "self"),
    (0b111001, "WRITE", "inv"), (0b111010, "FREE", "inv"), (0b111011, "DIV", "inv"),
    (0b111100, "THROW", "non"), (0b111101, "BREAK", "non"), (0b111110, "FUTURE_FAIL", "non"),
    (0b111111, "POP", "inv"),
]

# 1. 64 码全覆盖无重复
codes = [c for c, _, _ in OPS]
assert len(codes) == 64, f"only {len(codes)} ops"
assert len(set(codes)) == 64, "duplicate codes"
assert set(codes) == set(range(64)), "not full coverage"

# 2. 自逆操作真的自逆
for c, name, cat in OPS:
    if cat == "self":
        assert rc(c) == c, f"{name}({c:06b}) not self-inverse (rc={rc(c):06b})"

# 3. 强互逆对: rc(op) 的助记符存在且类别 inv
name_by_code = {c: n for c, n, _ in OPS}
cat_by_code = {c: cat for c, _, cat in OPS}
for c, name, cat in OPS:
    if cat == "inv":
        r = rc(c)
        assert cat_by_code[r] == "inv", f"{name}({c:06b}) rc={r:06b}({name_by_code[r]}) not inv"

# 4. 非互逆配对: rc(op) 的类别也是 non（码空间对称但不声称互逆）
for c, name, cat in OPS:
    if cat == "non":
        r = rc(c)
        assert cat_by_code[r] == "non", f"{name}({c:06b}) rc={r:06b}({name_by_code[r]}) not non"

# 5. 统计
inv_count = sum(1 for _, _, cat in OPS if cat == "inv")
self_count = sum(1 for _, _, cat in OPS if cat == "self")
non_count = sum(1 for _, _, cat in OPS if cat == "non")
print(f"强互逆: {inv_count} 码 = {inv_count//2} 对")
print(f"自逆:   {self_count} 码")
print(f"非互逆: {non_count} 码 = {non_count//2} 对")
print(f"合计:   {inv_count+self_count+non_count}")

print("\n=== 强互逆对 (MODE_A 保证) ===")
seen = set()
for c, name, cat in OPS:
    if cat == "inv" and c not in seen:
        r = rc(c)
        print(f"  {name}({c:06b}) <-> {name_by_code[r]}({r:06b})")
        seen.add(c); seen.add(r)

print("\n=== 自逆操作 ===")
for c, name, cat in OPS:
    if cat == "self":
        print(f"  {name}({c:06b})")

print("\n=== 非互逆配对 (仅码空间对称, MODE_A 不保证) ===")
seen = set()
for c, name, cat in OPS:
    if cat == "non" and c not in seen:
        r = rc(c)
        print(f"  {name}({c:06b}) <-> {name_by_code[r]}({r:06b})")
        seen.add(c); seen.add(r)

print("\nALL CHECKS PASSED")
