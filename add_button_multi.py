# -*- coding: utf-8 -*-
"""WinterTask: кнопка дежурств — квадратная как шестерёнка, вровень с ней, иконка-календарь."""
import hashlib, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
if not os.path.exists("index.html"):
    raise SystemExit("Положи скрипт рядом с index.html")

CAL_BTN = ('btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
           'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
           '<rect x="3.5" y="5" width="17" height="15.5"/>'
           '<path d="M3.5 9.5h17M8 3v4M16 3v4"/>'
           '<path d="M8 13.5h.01M12 13.5h.01M16 13.5h.01M8 17h.01M12 17h.01"/></svg>`;')

MOUNT = '''  // Квадратная кнопка вровень с шестерёнкой, слева от неё
  document.querySelectorAll('.duty-btn, #dutyBtn').forEach(function(n){ n.remove(); });
  var gear = document.querySelector('.gear');
  if (gear && gear.parentNode) {
    var group = document.createElement('div');
    group.id = 'duty-gear-group';
    gear.parentNode.insertBefore(group, gear);
    group.appendChild(btn);
    group.appendChild(gear);
  } else {
    btn.classList.add('duty-floating');
    document.body.appendChild(btn);
  }'''

CSS = '''/* кнопка дежурств — как .gear: 42x42, квадратная, в одной группе с шестерёнкой */
#duty-gear-group{display:flex;align-items:center;gap:8px;flex:0 0 auto}
#duty-trigger{
  width:42px;height:42px;flex:0 0 auto;
  border:1px solid var(--line);border-radius:0;
  background:transparent;color:var(--fg);
  display:flex;align-items:center;justify-content:center;
  cursor:pointer;margin:0;padding:0;
  transition:background .15s;
}
#duty-trigger:hover{background:var(--soft)}
#duty-trigger:active{transform:translateY(1px)}
#duty-trigger svg{width:20px;height:20px;display:block}
#duty-trigger.duty-floating{position:fixed;top:13px;right:70px;z-index:35;background:var(--bg)}

#duty-drawer {
  position: fixed; top: 0; right: 0; height: 100%; width: min(420px, 100vw);
  z-index: 51; background: var(--bg); border-left: 1px solid var(--line);
  transform: translateX(103%); transition: transform .3s cubic-bezier(.22,.8,.3,1);
  display: flex; flex-direction: column;
}
#duty-drawer.show { transform: none; }'''

html = open("index.html", encoding="utf-8").read()
if not os.path.exists("index.html.icon.bak"):
    open("index.html.icon.bak", "w", encoding="utf-8", newline="\n").write(html)

# 1. Убираем мёртвый старый блок стилей (id="duty-style", единственное число), если остался
html = re.sub(r'<style id="duty-style">.*?</style>\s*', '', html, flags=re.S)

# 2. Полностью переписываем актуальный блок стилей (id="duty-styles")
style = '<style id="duty-styles">\n' + CSS + '\n</style>'
html, n = re.subn(r'<style id="duty-styles">.*?</style>', lambda m: style, html, count=1, flags=re.S)
if n == 0:
    i = html.lower().find("</head>")
    if i == -1:
        raise SystemExit("В index.html нет </head>")
    html = html[:i] + style + "\n" + html[i:]
    print("Блок стилей создан заново")
else:
    print("Блок стилей переписан")

# 3. Правим JS дежурств: находим блок по маркеру, а не по хрупким шаблонам
k = html.find("window.__dutyInstalled")
if k == -1:
    raise SystemExit("Не найден скрипт дежурств (window.__dutyInstalled). Сначала выполни install_duty.py")
start = html.rfind("<script>", 0, k)
end = html.find("</script>", k) + len("</script>")
js = html[start:end]

if "duty-gear-group" in js:
    print("JS уже пропатчен — пропускаю правки скрипта")
else:
    js, n1 = re.subn(r'btn\.innerHTML\s*=\s*`[^`]*`;', lambda m: CAL_BTN, js, count=1)
    if n1 != 1:
        raise SystemExit("Не найдена строка btn.innerHTML — пришли index.html, поправлю точечно")
    if "document.body.appendChild(btn);" not in js:
        raise SystemExit("Не найдено крепление кнопки к body — пришли index.html")
    js = js.replace("document.body.appendChild(btn);", MOUNT, 1)
    print("Иконка заменена на календарь, кнопка перенесена к шестерёнке")

html = html[:start] + js + html[end:]

# 4. Самопроверка
assert "duty-gear-group" in html
assert "M3.5 9.5h17" in html
assert 'cx="12" cy="8" r="3.4"' not in js, "человечек всё ещё в кнопке"
assert "border-radius: 8px" not in html[html.find('id="duty-styles"'):html.find("</style>", html.find('id="duty-styles"'))]

with open("index.html", "w", encoding="utf-8", newline="\n") as f:
    f.write(html)

# 5. Обновляем версию PWA-кэша, чтобы офлайн-оболочка тоже освежилась
if os.path.exists("sw.js"):
    sw = open("sw.js", encoding="utf-8").read()
    h = hashlib.sha256()
    h.update(open("index.html", "rb").read())
    for p in ("duty.css", "duty.js"):
        if os.path.exists(p):
            h.update(open(p, "rb").read())
    sw = re.sub(r"var VERSION = '[^']*';", "var VERSION = 'wt-" + h.hexdigest()[:12] + "';", sw)
    with open("sw.js", "w", encoding="utf-8", newline="\n") as f:
        f.write(sw)
    print("Версия PWA-кэша обновлена")

print("\nГотово. Пересборка:")
print("  docker compose up -d --build")
print("Затем Ctrl+F5 в браузере.")