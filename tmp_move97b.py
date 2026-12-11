import pathlib, re
p = pathlib.Path('/workspace/work/ttokttok-v80/src/app.template.html')
s = p.read_text(encoding='utf-8')

# 1) remove debug probes
dbg1 = "  try { window.__dbg97 = { acc: typeof account, save: typeof saveAccount, role: typeof role, teachers: typeof teachers, chat: typeof chatStore, showTab: typeof showTab, t: typeof toast }; } catch (e) { window.__dbg97 = { err: String(e) }; }\n"
dbg2 = "  try { window.__dbg97b = { acc: typeof account, save: typeof saveAccount, role: typeof role, showTab: typeof showTab, t: typeof toast }; } catch (e) { window.__dbg97b = { err: String(e) }; }\n"
s = s.replace(dbg1, "").replace(dbg2, "")

# 2) cut block
start_marker = "  /* ===================================================================\n     v97 · 쏘카식 마이페이지"
end_marker = "    setTimeout(function () { try { TT97.render(); } catch (e) {} }, 900);\n  } catch (e) {}\n"
i = s.find(start_marker)
assert i != -1, "block start missing"
j = s.find(end_marker, i)
assert j != -1, "block end missing"
j += len(end_marker)
block = s[i:j]
s = s[:i] + s[j:]

# 3) insert inside TTMain, right before its final closing brace
anchor = "  try { window.__ttokttokInit87 = initV87; } catch (e) {}\n"
assert s.count(anchor) == 1, s.count(anchor)
s = s.replace(anchor, anchor + "\n" + block + "\n")
p.write_text(s, encoding='utf-8')
print("moved into TTMain", len(block))
