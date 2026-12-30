///|
/// Nodea-ACGT CLI：.nir 装配/执行/omega 一键面
fn main {
  let args = @env.args()
  let ua = []
  // js 目标：args[0]=node args[1]=脚本路径，用户参数从 2 起
  let start = 2
  let mut i = start
  while i < args.length() {
    ua.push(args[i])
    i = i + 1
  }
  if ua.length() == 0 {
    println(
      "用法: node cli.js run <file.nir> | omega <file.nir> <contract> | spec <db> <spec_id>",
    )
    return
  }
  match ua[0] {
    "run" => cmd_run(ua)
    "omega" => cmd_omega(ua)
    "spec" => cmd_spec(ua)
    _ => println("未知子命令: " + ua[0])
  }
}

///|
fn read_source(path : String) -> String {
  @fs.read_file_to_string(path, encoding="utf8") catch {
    _ => ""
  }
}

///|
fn cmd_run(ua : Array[String]) -> Unit {
  if ua.length() < 2 {
    println("run 需要 <file.nir>")
    return
  }
  let src = read_source(ua[1])
  if src == "" {
    println("读取失败或空文件: " + ua[1])
    return
  }
  let frames = @src.assemble(src)
  let m = @src.Machine::new()
  let mut pc = 0
  while pc < frames.length() && !m.halt {
    match m.step(frames[pc]) {
      Continue => pc = pc + 1
      JumpTo(t) => pc = if t >= 0 && t < frames.length() { t } else { pc + 1 }
      ReturnTo => pc = pc + 1
      Halted => ()
    }
  }
  println(
    "装配 " +
    frames.length().to_string() +
    " 帧 | halt=" +
    m.halt.to_string(),
  )
  for v in m.verdicts {
    println(
      "判定 " + v.criterion_id + " → " + v.status + " (" + v.reason + ")",
    )
  }
}

///|
fn cmd_omega(ua : Array[String]) -> Unit {
  // omega --from-spec <db> <spec_id>：直读 specs 表语料 → consume_omega（与 spec 子命令归一）
  if ua.length() >= 3 && ua[1] == "--from-spec" {
    if ua.length() < 4 {
      println("omega --from-spec 需要 <db_path> <spec_id>")
      return
    }
    let content = js_spec_content(ua[2], ua[3])
    if content == "" {
      println("语料不存在: " + ua[3] + " @ " + ua[2])
      return
    }
    let m = @src.Machine::new()
    let n = m.consume_omega(content)
    println("spec " + ua[3] + " 消费 " + n.to_string() + " 条断言:")
    for v in m.verdicts {
      println(
        "  判定 " +
        v.criterion_id +
        " → " +
        v.status +
        " (" +
        v.reason +
        ")",
      )
    }
    return
  }
  if ua.length() < 3 {
    println("omega 需要 <file.nir> <contract> | --from-spec <db> <spec_id>")
    return
  }
  let src = read_source(ua[1])
  if src == "" {
    println("读取失败或空文件: " + ua[1])
    return
  }
  println(@src.run_source_omega(src, ua[2]))
}

///|
/// node:sqlite 直读 specs 表（js FFI；process.getBuiltinModule 在 ESM 下可用，不依赖 require）
extern "js" fn js_spec_content(db_path : String, spec_id : String) -> String = "(db_path, spec_id) => { const { DatabaseSync } = process.getBuiltinModule('node:sqlite'); const db = new DatabaseSync(db_path); const row = db.prepare('SELECT content FROM specs WHERE id = ?').get(spec_id); db.close(); return row ? row.content : ''; }"

///|
/// spec 子命令：直读 fist-mbt specs 表语料 → consume_omega 反向链消费 → 回执输出
fn cmd_spec(ua : Array[String]) -> Unit {
  if ua.length() < 3 {
    println("spec 需要 <db_path> <spec_id>")
    return
  }
  let content = js_spec_content(ua[1], ua[2])
  if content == "" {
    println("语料不存在: " + ua[2] + " @ " + ua[1])
    return
  }
  let m = @src.Machine::new()
  let n = m.consume_omega(content)
  println("spec " + ua[2] + " 消费 " + n.to_string() + " 条断言:")
  for v in m.verdicts {
    println(
      "  判定 " + v.criterion_id + " → " + v.status + " (" + v.reason + ")",
    )
  }
}
