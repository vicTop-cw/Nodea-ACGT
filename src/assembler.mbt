/// .nir 文本装配器：SYNTAX/SYNTAX.md v0.1 文本语法 → 二进制帧
///
/// 覆盖子集：三段结构（data/code/meta）、助记符行（`%dst = OP operands` / 裸 `OP`）、
/// 标签行（`name:`）、跳转目标解析（标签 → 帧下标）、0x3E VERIFY 子码编码。
/// 词法：`;` 注释、空白分隔 token。

/// 助记符 → 操作码表（对齐 opcodes.mbt 64 槽 + 验证族）
pub fn mnemonic_to_opcode(m : String) -> Int {
  let pairs : Map[String, Int] = Map::from_array([
    ("PUSH", 0), ("DUP", 1), ("LOAD_IMM", 2), ("LOAD_MEM", 3), ("COPY", 4),
    ("CLEAR", 5), ("ADD", 6), ("NOT", 7), ("MUL", 8), ("INC", 9),
    ("MOD", 10), ("SWAP", 11), ("AND", 12), ("SHL", 13), ("ROL", 14),
    ("STORE_MEM", 15), ("JUMP", 16), ("JUMP_IF_ZERO", 17), ("JUMP_IF_POS", 18),
    ("SHR", 19), ("RETURN", 20), ("NOP", 21), ("APPEND", 22), ("FILL", 23),
    ("READ", 24), ("XOR", 25), ("LEN", 26), ("DEC", 27), ("COMMIT", 28),
    ("JUMP_IF_NEG", 29), ("FUTURE_CREATE", 30), ("DROP", 31),
    ("FUTURE_READY", 32), ("FUTURE_CANCEL", 33), ("AWAIT", 34), ("ROR", 35),
    ("THEN", 36), ("SEEK", 37), ("CMP4", 38), ("SUB", 39),
    ("ALLOC", 40), ("HALT", 41), ("NEG", 42), ("OVER", 43), ("SNAPSHOT", 44),
    ("CALL", 45), ("YIELD", 46), ("DISCARD", 47),
    ("TRY", 48), ("MOVE", 49), ("ROLLBACK", 50), ("OR", 51), ("CAST", 52),
    ("BRANCH4", 53), ("CATCH", 54), ("DELETE", 55),
    ("JOIN", 56), ("WRITE", 57), ("FREE", 58), ("DIV", 59), ("THROW", 60),
    ("BREAK", 61), ("FUTURE_FAIL", 62), ("POP", 63),
    ("BR2", 53), ("BR_EQ", 53),
    ("VERIFY", 62),  // 0x3E 验证扩展位（装配面 alias；执行面 VERIFY 子码族）
  ])
  match pairs.get(m) {
    Some(v) => v
    None => -1
  }
}

/// 装配单条指令行：助记符 + 操作数 → Frame
/// 形态：`%dst = OP a, b` | `OP imm` | `OP`
pub fn assemble_line(line : StringView, labels : Map[String, Int]) -> Frame? {
  let t = line.split(" ")
  let toks = []
  for tok in t {
    let tok = tok.trim()
    if tok != "" && !tok.has_prefix(";") {
      toks.push(tok)
    }
  }
  if toks.length() == 0 {
    return None
  }
  // 助记符 = 最后一个纯大写 token；立即数取数字 token
  let mut mne = ""
  let mut imm = 0
  
  for tok in toks {
    if is_upper_mnemonic(tok) {
      mne = tok.to_owned()
    }
    let n = parse_int(tok); if n >= 0 {
      imm = n
      
    }
  }
  let op = mnemonic_to_opcode(mne)
  if op < 0 {
    return None
  }
  // 跳转族：操作数为非数字（标签名）时解析为帧下标
  let mut main = imm.to_uint64()
  if (mne == "JUMP" || mne == "JUMP_IF_ZERO" || mne == "JUMP_IF_NEG" ||
      mne == "JUMP_IF_POS" || mne == "CALL" || mne == "BRANCH4") &&
     labels.get(toks[toks.length() - 1].to_owned()) is Some(t) {
    main = t.to_uint64()
  }
  // 双标签分支（br.eq %then, %else）：main = (else 下标 << 31) | then 下标
  if mne == "BR2" || mne == "BR_EQ" {
    let then_name = toks[toks.length() - 2].to_owned().split(",").collect()[0].to_owned()
    let else_name = toks[toks.length() - 1].to_owned().split(",").collect()[0].to_owned()
    if labels.get(then_name) is Some(t1) && labels.get(else_name) is Some(t2) {
      main = (t2.to_uint64() << 31) | t1.to_uint64()
    }
  }
  Some(Frame::{ opcode: op, label: 0, main, extra_blocks: [] })
}

fn is_upper_mnemonic(tok : StringView) -> Bool {
  let s = tok.to_owned()
  s.length() > 0 && s[0] >= 65 && s[0] <= 90
}

fn parse_int(tok : StringView) -> Int {
  if tok.length() == 0 {
    return -1
  }
  let s = tok.to_owned()
  let c = s[0]
  if c >= 48 && c <= 57 {
    let mut v = 0
    for ch in s {
      let d = ch.to_int() - 48
      if d >= 0 && d <= 9 { v = v * 10 + d }
    }
    v
  } else {
    -1
  }
}

/// 两遍装配：① 标签 → 帧下标 ② 构建帧并解析跳转目标
pub fn assemble(text : String) -> Array[Frame] {
  let raw = []
  for line in text.split("\n") {
    let line = line.trim()
    if line == "" || line.has_prefix(";") || line.has_prefix("@") {
      continue
    }
    if line == "data {" || line == "code {" || line == "meta {" || line == "}" {
      continue
    }
    raw.push(line)
  }
  // 第一遍：标签 → 帧下标（`name:` 定义在下一帧之前）
  let labels : Map[String, Int] = Map([], capacity=4)
  let mut idx = 0
  for line in raw {
    if line.has_suffix(":") {
      let name = line.split(":").collect()[0].to_owned()
      labels[name] = idx
    } else {
      idx = idx + 1
    }
  }
  // 第二遍：装配指令；跳转族操作数为标签名时解析为帧下标
  let frames = Array(capacity=8)
  for line in raw {
    if line.has_suffix(":") {
      continue
    }
    match assemble_line(line, labels) {
      Some(f) => frames.push(f)
      None => ()
    }
  }
  frames
}

/// 判定记录 → omega-corpus/v0.1 JSON 语料（裁定④：判定即 Omega 证据）
pub fn omega_json(m : Machine, contract : String) -> String {
  let parts = []
  for v in m.verdicts {
    let sev = if v.status == "fail" { "blocker" } else { "major" }
    parts.push("{\"criterion_id\":\"" + v.criterion_id +
               "\",\"status\":\"" + v.status +
               "\",\"severity\":\"" + sev +
               "\",\"evidence_id\":\"" + v.evidence_id +
               "\",\"reason\":\"" + v.reason + "\"}")
  }
  let mut joined = ""
  let mut first = true
  for p in parts {
    if !first {
      joined = joined + ","
    }
    joined = joined + p
    first = false
  }
  "{\"schema\":\"omega-corpus/v0.1\",\"source\":\"nodea-acgt\",\"contract\":\"" +
  contract + "\",\"traceable\":true,\"assertions\":[" + joined + "]}"
}

/// 端到端：.nir 文本 → 装配 → 执行 → omega JSON
pub fn run_source_omega(text : String, contract : String) -> String {
  let frames = assemble(text)
  let m = Machine::new()
  let mut pc = 0
  while pc < frames.length() && !(m.halt) {
    match m.step(frames[pc]) {
      Continue => pc = pc + 1
      JumpTo(t) => pc = if t >= 0 && t < frames.length() { t } else { pc + 1 }
      ReturnTo => pc = pc + 1
      Halted => ()
    }
  }
  omega_json(m, contract)
}
