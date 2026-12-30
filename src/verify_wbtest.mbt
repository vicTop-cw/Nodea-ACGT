///|
/// VERIFY 子码族白盒测试面
test "omega 映射：五态 → status/severity 规则" {
  assert_true(omega_status(Proved) == "pass")
  assert_true(omega_status(Violated) == "fail")
  assert_true(omega_status(Bounded) == "skip")
  assert_true(omega_severity(Violated) == "blocker")
  assert_true(omega_severity(Bounded) == "major")
  assert_true(omega_severity(Unknown) == "minor")
}

///|
test "⊢ 前置断言：holds=proved / !holds=violated" {
  let m = Machine::new()
  m.assert_pre("oblig-1", true, "deps non-empty")
  m.assert_pre("oblig-2", false, "deps empty")
  assert_true(m.verdicts.length() == 2)
  assert_true(m.verdicts[0].status == "pass")
  assert_true(m.verdicts[1].status == "fail")
}

///|
test "⊭ 反驳：结论成立即 violated" {
  let m = Machine::new()
  m.refute("oblig-3", true, "conclusion unexpectedly holds")
  assert_true(m.verdicts[0].status == "fail")
}

///|
test "∀/∃：全称反例即停、存在搜索 witness" {
  let m = Machine::new()
  m.forall("oblig-4", [true, true, false], "forall ready(d)")
  m.exists("oblig-5", [false, true], "exists witness")
  assert_true(m.verdicts[0].status == "fail")
  assert_true(m.verdicts[1].status == "pass")
}

///|
test "预算计量：耗尽降级 $bounded" {
  let m = Machine::new()
  m.budget_check("oblig-6", 3, 5, "within budget")
  m.budget_check("oblig-7", 9, 5, "over budget")
  assert_true(m.verdicts[0].status == "pass")
  assert_true(m.verdicts[1].status == "skip")
}

///|
test "谓词筛选域：∀ 节点集 [0,n) + 谓词函数（裁定③）" {
  let m = Machine::new()
  // 节点集 [0,4)：偶数节点满足就绪谓词
  m.forall_pred("oblig-8", 4, fn(i) { i % 2 == 0 }, "forall ready(even)")
  // 节点 [1] 不满足 → 反例 witness@node 1
  assert_true(m.verdicts[0].status == "fail")
  assert_true(m.verdicts[0].reason.contains("witness@node 1"))
}

///|
test "谓词筛选域：∃ witness 捕获" {
  let m = Machine::new()
  m.exists_pred("oblig-9", 6, fn(i) { i == 4 }, "exists cycle(w)")
  assert_true(m.verdicts[0].status == "pass")
  assert_true(m.verdicts[0].reason.contains("witness@node 4"))
}

///|
test "omega 反向链：specs 表语料 → consume_omega → 判定记录" {
  let corpus = "OMEGA-AUTHOR: human_steward\n{\n  \"schema\": \"omega-corpus/v0.1\",\n  \"source\": \"nodea-acgt\",\n  \"contract\": \"acgt-demo\",\n  \"traceable\": true,\n  \"assertions\": [\n    {\"criterion_id\": \"demo-arithmetic\", \"status\": \"pass\", \"severity\": \"major\", \"evidence_id\": \"stable-demo-arithmetic\", \"reason\": \"LOAD_IMM 7 + LOAD_IMM 5 + ADD = 12（栈顶实测）\"},\n    {\"criterion_id\": \"demo-label-jump\", \"status\": \"pass\", \"severity\": \"major\", \"evidence_id\": \"stable-demo-label-jump\", \"reason\": \"JUMP done → 帧下标 5 符号跳转（两遍装配解析）\"}\n  ],\n  \"note\": \"样例由 run_source_omega(examples/demo.nir) 端到端产出；判定记录由 0x3E VERIFY 子码族语义生成（映射草案 v0.2 §7 字段对表）\"\n}\n\n"
  let m = Machine::new()
  let n = m.consume_omega(corpus)
  // 语料两条断言逐字消费（OMEGA-AUTHOR 头与元字段跳过）
  assert_true(n == 2)
  assert_true(m.verdicts[0].criterion_id == "demo-arithmetic")
  assert_true(m.verdicts[0].status == "pass")
  assert_true(m.verdicts[1].criterion_id == "demo-label-jump")
}
