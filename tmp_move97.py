import pathlib
p = pathlib.Path('/workspace/work/ttokttok-v80/src/app.template.html')
s = p.read_text(encoding='utf-8')
start_marker = "  /* ===================================================================\n     v97 · 쏘카식 마이페이지"
end_marker = "    setTimeout(function () { try { TT97.render(); } catch (e) {} }, 900);\n  } catch (e) {}\n"
i = s.find(start_marker)
assert i != -1, "start not found"
j = s.find(end_marker, i)
assert j != -1, "end not found"
j = j + len(end_marker)
block = s[i:j]
s2 = s[:i] + s[j:]
anchor = "\n  boot();\n})();\n</script>"
k = s2.find(anchor)
assert k != -1, "anchor not found"
s2 = s2[:k] + "\n" + block + "\n  boot();\n})();\n</script>" + s2[k+len(anchor):]
p.write_text(s2, encoding='utf-8')
print("moved", len(block))
