"""模拟 opcodes.mbt + frame.mbt 的逻辑验证"""

def rc(c):
    b = [(c >> i) & 1 for i in range(6)]
    return (1-b[0])<<5 | (1-b[1])<<4 | (1-b[2])<<3 | (1-b[3])<<2 | (1-b[4])<<1 | (1-b[5])

OPS = {
    "PUSH":0b000000,"DUP":0b000001,"LOAD_IMM":0b000010,"LOAD_MEM":0b000011,
    "COPY":0b000100,"CLEAR":0b000101,"ADD":0b000110,"NOT":0b000111,
    "MUL":0b001000,"INC":0b001001,"MOD":0b001010,"SWAP":0b001011,
    "AND":0b001100,"SHL":0b001101,"ROL":0b001110,"STORE_MEM":0b001111,
    "JUMP":0b010000,"JUMP_IF_ZERO":0b010001,"JUMP_IF_POS":0b010010,"SHR":0b010011,
    "RETURN":0b010100,"NOP":0b010101,"APPEND":0b010110,"FILL":0b010111,
    "READ":0b011000,"XOR":0b011001,"LEN":0b011010,"DEC":0b011011,
    "COMMIT":0b011100,"JUMP_IF_NEG":0b011101,"FUTURE_CREATE":0b011110,"DROP":0b011111,
    "FUTURE_READY":0b100000,"FUTURE_CANCEL":0b100001,"AWAIT":0b100010,"ROR":0b100011,
    "THEN":0b100100,"SEEK":0b100101,"CMP4":0b100110,"SUB":0b100111,
    "ALLOC":0b101000,"HALT":0b101001,"NEG":0b101010,"OVER":0b101011,
    "SNAPSHOT":0b101100,"CALL":0b101101,"YIELD":0b101110,"DISCARD":0b101111,
    "TRY":0b110000,"MOVE":0b110001,"ROLLBACK":0b110010,"OR":0b110011,
    "CAST":0b110100,"BRANCH4":0b110101,"CATCH":0b110110,"DELETE":0b110111,
    "JOIN":0b111000,"WRITE":0b111001,"FREE":0b111010,"DIV":0b111011,
    "THROW":0b111100,"BREAK":0b111101,"FUTURE_FAIL":0b111110,"POP":0b111111,
}
SELF_INV = {"NOT","SWAP","NOP","XOR","CMP4","NEG","CAST","JOIN"}
STRONG_INV = {"PUSH","POP","LOAD_MEM","STORE_MEM","COPY","DELETE","CLEAR","FILL",
    "ADD","SUB","MUL","DIV","INC","DEC","SHL","SHR","ROL","ROR",
    "READ","WRITE","FUTURE_CREATE","FUTURE_CANCEL","ALLOC","FREE","SNAPSHOT","ROLLBACK"}
name_by_code = {v: k for k, v in OPS.items()}

def category(n):
    if n in SELF_INV: return "self"
    if n in STRONG_INV: return "inv"
    return "non"

# 1-6: opcodes 验证
codes = list(OPS.values())
assert len(codes)==64 and len(set(codes))==64 and set(codes)==set(range(64))
print("[1] 64 opcodes full coverage: OK")
assert all(rc(rc(c))==c for c in codes)
print("[2] rc involution: OK")
for n in SELF_INV: assert rc(OPS[n])==OPS[n]
print("[3] 8 self-inverse: OK")
for n in STRONG_INV: assert category(name_by_code[rc(OPS[n])])=="inv"
print("[4] 13 strong-inverse closed: OK")
for n,c in OPS.items():
    if category(n)=="non": assert category(name_by_code[rc(c)])=="non"
print("[5] 15 non-inverse closed: OK")
assert rc(OPS["PUSH"])==OPS["POP"] and rc(OPS["ADD"])==OPS["SUB"] and rc(OPS["NOT"])==OPS["NOT"]
print("[6] key pairs PUSH/POP ADD/SUB NOT: OK")

# 7: frame round-trip（SPECS §1.3: bit63 符号, bit62-61 扩展块数, bit60-0 数据）
# encode 据 extra 长度设置 bit62-61；decode 读 bit62-61 为 extra_count 并清零
SIGN = 1 << 63
DATA = (1 << 61) - 1  # bit60-0

def encode(opcode, label, main, extra):
    extra_count = len(extra)
    # bit63 保留 main 符号, bit62-61=extra_count, bit60-0 保留 main 数据
    main_enc = (main & SIGN) | (extra_count << 61) | (main & DATA)
    bs = [(opcode & 0b111111) | ((label & 0b11) << 6)]
    for i in range(8):
        bs.append((main_enc >> (56 - i*8)) & 0xFF)
    for blk in extra:
        for i in range(8):
            bs.append((blk >> (56 - i*8)) & 0xFF)
    return bs

def decode(bs):
    if len(bs) < 9: return None
    header = bs[0]
    op = header & 0b111111
    lab = (header >> 6) & 0b11
    main = 0
    for i in range(8):
        main = (main << 8) | (bs[i+1] & 0xFF)
    extra_count = (main >> 61) & 0b11
    # 清 bit62-61，保留 bit63 符号 + bit60-0 数据
    main_data = (main & SIGN) | (main & DATA)
    if len(bs) < 9 + extra_count*8: return None
    extra = []
    for i in range(extra_count):
        blk = 0; off = 9 + i*8
        for j in range(8):
            blk = (blk << 8) | (bs[off+j] & 0xFF)
        extra.append(blk)
    return (op, lab, main_data, extra)

# U8: opcode=0, label=0, main=42
assert decode(encode(0, 0, 42, [])) == (0, 0, 42, [])
# I32 正数: opcode=6, label=1, main=12345
assert decode(encode(6, 1, 12345, [])) == (6, 1, 12345, [])
# I32 负数按 SPECS 编码: bit63=1, bit60-0=12345
neg_main = SIGN | 12345
assert decode(encode(6, 1, neg_main, [])) == (6, 1, neg_main, [])
# U64: opcode=3, label=2, main=0xDEADBEEF_C0FFEE
assert decode(encode(3, 2, 0xDEADBEEF_C0FFEE, [])) == (3, 2, 0xDEADBEEF_C0FFEE, [])
# PTR_LONG: opcode=0b010010, main=0x1000, extra=3 块
r = decode(encode(0b010010, 0, 0x1000, [0x10000000, 0x20000000, 0x30000000]))
assert r == (0b010010, 0, 0x1000, [0x10000000, 0x20000000, 0x30000000]), f"PTR_LONG: {r}"
# CMP4: opcode=0b100110=38
assert decode(encode(0b100110, 0, 0x0001_0002_0003_0004, [])) == (0b100110, 0, 0x0001_0002_0003_0004, [])
print("[7] frame round-trip (U8/I32+/I32-/U64/PTR_LONG/CMP4): OK")

# 8: datatype 无重复
DT = [0b000000,0b000001,0b000010,0b000011,0b000100,0b000101,0b000110,0b000111,
 0b001000,0b001001,0b001010,0b001011,0b010000,0b010001,0b010010,0b010011,
 0b011000,0b011001,0b011010,0b100000,0b100001,0b100010,0b100011,
 0b101000,0b101001,0b101010,0b101011,0b110000,0b110001,0b110010,0b110011,
 0b110100,0b110101,0b110110,0b110111,0b111000,0b111001,0b111010,0b111011,0b111100]
assert len(DT) == len(set(DT))
print(f"[8] {len(DT)} datatype tags no duplicate: OK")

print("\n=== ALL CHECKS PASSED ===")
