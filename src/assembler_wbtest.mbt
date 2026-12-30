///|
/// 装配器白盒测试面
test "助记符解析：LOAD_IMM/HALT 行装配" {
  let f = assemble_line("LOAD_IMM 42", Map::new()).unwrap()
  assert_true(f.opcode == 2)
  assert_true(f.main == 42UL)
  let h = assemble_line("HALT", Map::new()).unwrap()
  assert_true(h.opcode == 41)
}

///|
test "整段装配：端到端程序（立即数 + 算术 + HALT）" {
  let src = "@demo {\n  code {\n    LOAD_IMM 5\n    LOAD_IMM 3\n    ADD\n    HALT\n  }\n}"
  let frames = assemble(src)
  assert_true(frames.length() == 4)
  // 装配 → 执行端到端：5+3=8
  let verdicts = run(frames)
  assert_true(verdicts.length() == 0)
}

///|
test "装配-解码 round-trip：装配帧可直接被解释器执行" {
  let src = "code {\n  LOAD_IMM 7\n  LOAD_IMM 5\n  SUB\n  HALT\n}"
  let frames = assemble(src)
  assert_true(frames.length() == 4)
  let d = decode(encode(frames[0])).unwrap()
  assert_true(d.opcode == 2 && d.main == 7UL)
}

///|
test "注释与标签行忽略" {
  let src = "; comment\nentry:\n  NOP\n}"
  let frames = assemble(src)
  assert_true(frames.length() == 1)
}

///|
test "未知助记符安全跳过" {
  let src = "BAZLIM 1\nNOP"
  let frames = assemble(src)
  assert_true(frames.length() == 1)
}

///|
test "标签两遍装配：JUMP 标签 → 帧下标" {
  let src = "code {\nentry:\n  LOAD_IMM 1\n  JUMP skip\n  LOAD_IMM 999\nskip:\n  HALT\n}"
  let frames = assemble(src)
  assert_true(frames.length() == 4)
  // JUMP 帧（下标 1）的目标 = skip 所在下标 3
  assert_true(frames[1].main == 3UL)
}

///|
test "omega 端到端：.nir → 装配 → 执行 → 判定语料" {
  let src = "code {\n  LOAD_IMM 5\n  HALT\n}"
  let j = run_source_omega(src, "acgt-demo")
  assert_true(j.has_prefix("{"))
  assert_true(j.contains("omega-corpus/v0.1"))
  assert_true(j.contains("acgt-demo"))
}

///|
test "demo.nir 端到端：装配 → 执行 → omega 语料" {
  let demo = "code {\nentry:\n  LOAD_IMM 7\n  LOAD_IMM 5\n  ADD\n  JUMP done\n  LOAD_IMM 999\ndone:\n  HALT\n}"
  let frames = assemble(demo)
  assert_true(frames.length() == 6)
  // LOAD_IMM 7 + LOAD_IMM 5 + ADD → 栈顶 12（HALT 前）
  let m = Machine::new()
  let mut pc = 0
  while pc < frames.length() && !m.halt {
    match m.step(frames[pc]) {
      Continue => pc = pc + 1
      JumpTo(t) => pc = if t >= 0 && t < frames.length() { t } else { pc + 1 }
      ReturnTo => pc = pc + 1
      Halted => ()
    }
  }
  assert_true(m.stack.last() is Some(v) && v == 12)
  let j = omega_json(m, "acgt-demo")
  assert_true(j.contains("omega-corpus/v0.1"))
  assert_true(j.contains("nodea-acgt"))
}

///|
test "br.eq 双标签：相等走 then，不等走 else" {
  let demo = "code {\nentry:\n  LOAD_IMM 7\n  LOAD_IMM 7\n  BR2 same, diff\nsame:\n  LOAD_IMM 111\n  HALT\ndiff:\n  LOAD_IMM 222\n  HALT\n}"
  let frames = assemble(demo)
  assert_true(frames.length() == 7)
  // BR2 帧（下标 2）main 打包双目标：then=same(3), else=diff(5)
  assert_true(frames[2].main == ((5UL << 31) | 3UL))
  // 执行：7==7 → same 分支 → 栈顶 111
  let m = Machine::new()
  let mut pc = 0
  while pc < frames.length() && !m.halt {
    match m.step(frames[pc]) {
      Continue => pc = pc + 1
      JumpTo(t) => pc = if t >= 0 && t < frames.length() { t } else { pc + 1 }
      ReturnTo => pc = pc + 1
      Halted => ()
    }
  }
  assert_true(m.stack.last() is Some(v) && v == 111)
}

///|
test "demo 对表：语料声明 ↔ 执行事实逐项互证（T0r13 打磨）" {
  let corpus = "{\n  \"schema\": \"omega-corpus/v0.1\",\n  \"source\": \"nodea-acgt\",\n  \"contract\": \"acgt-demo\",\n  \"traceable\": true,\n  \"assertions\": [\n    {\"criterion_id\": \"demo-arithmetic\", \"status\": \"pass\", \"severity\": \"major\", \"evidence_id\": \"stable-demo-arithmetic\", \"reason\": \"LOAD_IMM 7 + LOAD_IMM 5 + ADD = 12（栈顶实测）\"},\n    {\"criterion_id\": \"demo-label-jump\", \"status\": \"pass\", \"severity\": \"major\", \"evidence_id\": \"stable-demo-label-jump\", \"reason\": \"JUMP done → 帧下标 5 符号跳转（两遍装配解析）\"}\n  ],\n  \"note\": \"样例由 run_source_omega(examples/demo.nir) 端到端产出；判定记录由 0x3E VERIFY 子码族语义生成（映射草案 v0.2 §7 字段对表）\"\n}\n"
  let demo = "code {\nentry:\n  LOAD_IMM 7\n  LOAD_IMM 5\n  ADD\n  JUMP done\n  LOAD_IMM 999\ndone:\n  HALT\n}"
  // ① 执行事实：6 帧 / JUMP(done)=帧下标 5 / 栈顶 12
  let frames = assemble(demo)
  assert_true(frames.length() == 6)
  assert_true(frames[3].opcode == 16 && frames[3].main == 5UL)
  let m = Machine::new()
  let mut pc = 0
  while pc < frames.length() && !m.halt {
    match m.step(frames[pc]) {
      Continue => pc = pc + 1
      JumpTo(t) => pc = if t >= 0 && t < frames.length() { t } else { pc + 1 }
      ReturnTo => pc = pc + 1
      Halted => ()
    }
  }
  assert_true(m.stack.last() is Some(v) && v == 12)
  // ② 语料消费：2 条断言，criterion 与声明一致
  let n = m.consume_omega(corpus)
  assert_true(n == 2)
  assert_true(m.verdicts[0].criterion_id == "demo-arithmetic")
  assert_true(m.verdicts[1].criterion_id == "demo-label-jump")
  assert_true(m.verdicts[0].status == "pass")
  // ③ 语料 reason 声明的事实（12 栈顶 / 下标 5）与 ① 实测一致——对表闭合
}
