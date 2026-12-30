/// Frame 编解码器与测试（UInt64 位宽修正版）
///
/// 基于 UNIFIED_SPEC v1.0 §1：72-bit 帧 = [6 bit opcode][2 bit label][64 bit main]
/// main：[bit63 符号][bit62-61 extra_blocks 数][bit60-0 数据]
/// opcode 字段在代码段解释为操作码，在数据段解释为 DataType（按所在段区分）。

///|
/// 72-bit 帧
pub struct Frame {
  opcode : Int32 // 6 bit
  label : Int32 // 2 bit
  main : UInt64 // 64 bit 主块
  extra_blocks : Array[UInt64]
}

///|
/// 从操作码构造（代码段）
pub fn from_opcode(
  op : Int32,
  label : Int32,
  main : UInt64,
  extra : Array[UInt64],
) -> Frame {
  Frame::{ opcode: op, label, main, extra_blocks: extra, }
}

///|
/// 从数据类型构造（数据段）
pub fn from_datatype(
  dt : Int32,
  label : Int32,
  main : UInt64,
  extra : Array[UInt64],
) -> Frame {
  Frame::{ opcode: dt, label, main, extra_blocks: extra, }
}

///|
/// 编码为字节数组（9 + 8*extra 字节，大端）
pub fn encode(self : Frame) -> Array[Int32] {
  let bytes = Array(capacity=9)
  let extra_count = self.extra_blocks.length()
  // bit63 符号保留，bit62-61 = extra_count，bit60-0 = 数据
  let sign = self.main & 0x8000_0000_0000_0000UL
  let main_enc = sign |
    (extra_count.to_uint64() << 61) |
    (self.main & 0x1FFF_FFFF_FFFF_FFFFUL)
  bytes.push((self.opcode & 0b111111) | ((self.label & 0b11) << 6))
  for i in 0..<8 {
    bytes.push(((main_enc >> (56 - i * 8)) & 0xFFUL).to_int())
  }
  for block in self.extra_blocks {
    for i in 0..<8 {
      bytes.push(((block >> (56 - i * 8)) & 0xFFUL).to_int())
    }
  }
  bytes
}

///|
/// 从字节数组解码（大端）
pub fn decode(bytes : Array[Int32]) -> Frame? {
  if bytes.length() < 9 {
    return None
  }
  let header = bytes[0]
  let opcode = header & 0b111111
  let label = (header >> 6) & 0b11
  let mut main : UInt64 = 0UL
  for i in 0..<8 {
    main = (main << 8) | bytes[i + 1].to_uint64()
  }
  let extra_count = ((main >> 61) & 3UL).to_int()
  let main_data = (main & 0x8000_0000_0000_0000UL) |
    (main & 0x1FFF_FFFF_FFFF_FFFFUL)
  let base_len = 9 + extra_count * 8
  if bytes.length() < base_len {
    return None
  }
  let extra_blocks = Array(capacity=extra_count)
  for i in 0..<extra_count {
    let mut block : UInt64 = 0UL
    let offset = 9 + i * 8
    for j in 0..<8 {
      block = (block << 8) | bytes[offset + j].to_uint64()
    }
    extra_blocks.push(block)
  }
  Some(Frame::{ opcode, label, main: main_data, extra_blocks, })
}

///|
pub fn frame_count(self : Frame) -> Int32 {
  1 + self.extra_blocks.length()
}

///|
pub fn total_bytes(self : Frame) -> Int32 {
  9 + self.extra_blocks.length() * 8
}

// ===== Round-trip 测试 =====

///|
pub fn test_u8() -> Bool {
  let f = from_datatype(0, 0, 42UL, [])
  match decode(encode(f)) {
    Some(d) => d.opcode == 0 && d.label == 0 && d.main == 42UL
    None => false
  }
}

///|
pub fn test_i32() -> Bool {
  let f = from_datatype(6, 1, 12345UL, [])
  match decode(encode(f)) {
    Some(d) => d.opcode == 6 && d.label == 1 && d.main == 12345UL
    None => false
  }
}

///|
pub fn test_i32_neg() -> Bool {
  let neg : UInt64 = 0x8000_0000_0000_0000UL | 12345UL
  let f = from_datatype(6, 1, neg, [])
  match decode(encode(f)) {
    Some(d) => d.main == neg
    None => false
  }
}

///|
pub fn test_u64() -> Bool {
  let f = from_datatype(3, 2, 0xDEADBEEF_C0FFEEUL, [])
  match decode(encode(f)) {
    Some(d) => d.opcode == 3 && d.main == 0xDEADBEEF_C0FFEEUL
    None => false
  }
}

///|
pub fn test_ptr_long() -> Bool {
  let f = from_datatype(0b010010, 0, 0x1000UL, [
    0x10000000UL, 0x20000000UL, 0x30000000UL,
  ])
  match decode(encode(f)) {
    Some(d) =>
      d.opcode == 0b010010 &&
      d.main == 0x1000UL &&
      d.extra_blocks.length() == 3 &&
      d.extra_blocks[0] == 0x10000000UL
    None => false
  }
}

///|
pub fn test_cmp4() -> Bool {
  let f = from_opcode(0b100110, 0, 0x0001_0002_0003_0004UL, [])
  match decode(encode(f)) {
    Some(d) => d.opcode == 0b100110 && d.main == 0x0001_0002_0003_0004UL
    None => false
  }
}

///|
pub fn test_push_pop() -> Bool {
  rc(PUSH) == POP && rc(POP) == PUSH
}

///|
pub fn test_add_sub() -> Bool {
  rc(ADD) == SUB && rc(SUB) == ADD
}

///|
pub fn test_not_self_inverse() -> Bool {
  rc(NOT) == NOT
}

///|
pub fn run_all_tests() -> Bool {
  test_u8() &&
  test_i32() &&
  test_i32_neg() &&
  test_u64() &&
  test_ptr_long() &&
  test_cmp4() &&
  test_push_pop() &&
  test_add_sub() &&
  test_not_self_inverse() &&
  verify_opcode_table()
}
