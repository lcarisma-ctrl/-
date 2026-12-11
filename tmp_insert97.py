import pathlib
p = pathlib.Path('/workspace/work/ttokttok-v80/src/app.template.html')
s = p.read_text(encoding='utf-8')
block = pathlib.Path('/workspace/work/ttokttok-v80/tmp_v97block.js').read_text(encoding='utf-8')
anchor = "\n  boot();\n})();\n</script>"
assert s.count(anchor) == 1, s.count(anchor)
s = s.replace(anchor, "\n" + block + "\n  boot();\n})();\n</script>")
p.write_text(s, encoding='utf-8')
print("inserted", len(block))
