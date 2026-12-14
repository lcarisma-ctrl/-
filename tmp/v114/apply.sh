set -e
git checkout -- src/app.template.html
python3 tmp/v114/edit_v114.py
python3 tmp/v114/css_v114.py
python3 build.py
python3 - <<'PY'
import re
t=open('index.html',encoding='utf-8').read()
css=re.findall(r'<style[^>]*>(.*?)</style>',t,re.S)[0]
print('CSS',len(css),'spare',550500-len(css),'braces',css.count('{'),css.count('}'))
PY
