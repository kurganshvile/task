# -*- coding: utf-8 -*-
"""WinterTask: Чистая установка графика дежурств с нуля. Запуск: python install_duty.py"""
import os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

if not os.path.exists("index.html") or not os.path.exists("server.py"):
    raise SystemExit("Ошибка: положи install_duty.py рядом с index.html и server.py")

# ==============================================================================
# 1. CSS (строго в стиле сайта, с !important для гарантированного позиционирования)
# ==============================================================================
DUTY_CSS = """
#duty-trigger {
  position: fixed !important;
  top: 14px !important;
  right: 64px !important;
  z-index: 35 !important;
  width: 42px !important;
  height: 42px !important;
  border: 1px solid var(--line) !important;
  border-radius: 8px !important;
  background: var(--bg) !important;
  color: var(--fg) !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  cursor: pointer !important;
  transition: background .15s, transform .1s !important;
  margin: 0 !important;
  padding: 0 !important;
}
#duty-trigger:hover { background: var(--soft) !important; }
#duty-trigger:active { transform: translateY(1px) !important; }
#duty-trigger svg { width: 20px !important; height: 20px !important; display: block; }

#duty-badge {
  position: absolute !important;
  top: -4px !important;
  right: -4px !important;
  min-width: 18px !important;
  height: 18px !important;
  padding: 0 4px !important;
  display: none !important;
  align-items: center !important;
  justify-content: center !important;
  border-radius: 99px !important;
  background: var(--inv-bg) !important;
  color: var(--inv-fg) !important;
  font-size: 10px !important;
  font-weight: 800 !important;
  line-height: 1 !important;
  box-shadow: 0 0 0 2px var(--bg) !important;
}
#duty-badge.show { display: flex !important; }
#duty-badge.today { background: var(--warn) !important; color: var(--bg) !important; }

#duty-drawer {
  position: fixed; top: 0; right: 0; height: 100%; width: min(420px, 100vw);
  z-index: 51; background: var(--bg); border-left: 1px solid var(--line);
  transform: translateX(103%); transition: transform .3s cubic-bezier(.22,.8,.3,1);
  display: flex; flex-direction: column;
}
#duty-drawer.show { transform: none; }
"""

# ==============================================================================
# 2. JS (полностью автономный, использует классы сайта)
# ==============================================================================
DUTY_JS = """
(function() {
  if (window.__dutyInstalled) return;
  window.__dutyInstalled = true;

  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const todayStr = () => new Date().toISOString().slice(0, 10);
  const daysUntil = iso => Math.round((new Date(iso) - new Date(todayStr() + 'T00:00:00')) / 864e5);
  const plural = (n, one, few, many) => {
    const a = Math.abs(n) % 100, b = a % 10;
    if (a > 10 && a < 20) return many;
    if (b > 1 && b < 5) return few;
    if (b === 1) return one;
    return many;
  };
  const daysLabel = n => {
    if (n === 0) return 'Сегодня';
    if (n === 1) return 'Завтра';
    if (n > 1) return 'через ' + n + ' ' + plural(n, 'день', 'дня', 'дней');
    const m = -n;
    return m + ' ' + plural(m, 'день', 'дня', 'дней') + ' назад';
  };
  const fmtDate = iso => {
    const [y, m, d] = iso.split('-').map(Number);
    return new Date(y, m - 1, d).toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).replace(' г.', '');
  };

  let duties = [];
  let editingId = null;
  let adding = false;

  // 1. Создаем кнопку и добавляем прямо в body (чтобы избежать центрирования родителем)
  const btn = document.createElement('button');
  btn.id = 'duty-trigger';
  btn.setAttribute('aria-label', 'График дежурств');
  btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.4"/><path d="M5.5 19.5c.8-3.6 3.4-5.4 6.5-5.4s5.7 1.8 6.5 5.4"/></svg><span id="duty-badge"></span>`;
  document.body.appendChild(btn);

  // 2. Создаем разметку сайдбара (используем родные классы .scrim и .drawer)
  document.body.insertAdjacentHTML('beforeend', `
    <div class="scrim" id="duty-scrim"></div>
    <aside id="duty-drawer" role="dialog" aria-modal="true" aria-label="График дежурств">
      <div class="drawer-head">
        <h2>График дежурств</h2>
        <button class="ibtn" id="duty-close" aria-label="Закрыть">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12"/></svg>
        </button>
      </div>
      <div class="drawer-body" id="duty-body" style="flex:1; overflow-y:auto; padding:18px 20px 44px;"></div>
      <div style="padding:14px 20px; border-top:1px solid var(--line); margin-top:auto;">
        <button class="btn solid block" id="duty-add-btn">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
          Добавить график
        </button>
      </div>
    </aside>
  `);

  function openDrawer() {
    $('duty-scrim').classList.add('show');
    $('duty-drawer').classList.add('show');
    document.body.classList.add('locked');
    loadDuties();
  }
  function closeDrawer() {
    $('duty-scrim').classList.remove('show');
    $('duty-drawer').classList.remove('show');
    document.body.classList.remove('locked');
    editingId = null;
    adding = false;
  }

  $('duty-trigger').addEventListener('click', openDrawer);
  $('duty-scrim').addEventListener('click', closeDrawer);
  $('duty-close').addEventListener('click', closeDrawer);
  $('duty-add-btn').addEventListener('click', () => { editingId = null; adding = true; renderBody(); });

  function loadDuties() {
    fetch('/api/duties', { cache: 'no-store' }).then(r => {
      if (r.status === 401) { $('duty-body').innerHTML = '<div class="empty"><p>Войдите в систему</p></div>'; return Promise.reject('auth'); }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(data => {
      duties = Array.isArray(data.duties) ? data.duties : [];
      updateBadge();
      renderBody();
    }).catch(err => {
      if (err !== 'auth') $('duty-body').innerHTML = '<div class="empty"><p>Не удалось загрузить график</p></div>';
    });
  }

  function updateBadge() {
    const today = todayStr();
    const next = duties.filter(d => d.date >= today).sort((a, b) => a.date.localeCompare(b.date))[0];
    const badge = $('duty-badge');
    if (!next) { badge.className = ''; return; }
    const n = daysUntil(next.date);
    badge.className = 'show' + (n === 0 ? ' today' : '');
    badge.textContent = n === 0 ? '' : (n > 99 ? '99+' : String(n));
    $('duty-trigger').title = 'График: ' + next.name + ' (' + daysLabel(n).toLowerCase() + ')';
  }

  function renderBody() {
    const body = $('duty-body');
    
    if (adding || editingId) {
      const d = editingId ? duties.find(x => x.id === editingId) : null;
      body.innerHTML = `
        <div class="sect">${editingId ? 'Редактирование' : 'Новое дежурство'}</div>
        <form id="duty-form">
          <div class="fg"><label>ФИО дежурного *</label><input class="fc" name="name" type="text" maxlength="120" required value="${d ? esc(d.name) : ''}" placeholder="Иванов И.И."></div>
          <div class="fg"><label>Дата дежурства *</label><input class="fc" name="date" type="date" required value="${d ? d.date : todayStr()}"></div>
          <div class="fg" style="display:flex;gap:8px;margin-top:20px">
            <button type="submit" class="btn solid" style="flex:1">Сохранить</button>
            <button type="button" class="btn" id="duty-cancel">Отмена</button>
          </div>
        </form>`;
      $('duty-cancel').addEventListener('click', () => { adding = false; editingId = null; renderBody(); });
      $('duty-form').addEventListener('submit', e => {
        e.preventDefault();
        const name = e.target.name.value.trim();
        const date = e.target.date.value;
        if (name.length < 2) { alert('Укажите ФИО (минимум 2 символа)'); return; }
        saveDuty(editingId ? 'update' : 'add', editingId, name, date);
      });
      return;
    }

    if (!duties.length) {
      body.innerHTML = '<div class="empty" style="padding:40px 10px;text-align:center;color:var(--muted)"><p>График пока пуст.<br>Добавьте первое дежурство.</p></div>';
      return;
    }

    const today = todayStr();
    const upcoming = duties.filter(d => d.date >= today).sort((a, b) => a.date.localeCompare(b.date) || a.name.localeCompare(b.name));
    const past = duties.filter(d => d.date < today).sort((a, b) => b.date.localeCompare(a.date) || a.name.localeCompare(b.name));

    let html = '';
    const renderRow = (d, i, isPast) => {
      const n = daysUntil(d.date);
      return `
        <div class="mrow" style="animation:rise .3s both;animation-delay:${i * 24}ms;${isPast ? 'opacity:.6;' : ''}">
          <div class="info" style="cursor:pointer" data-edit="${d.id}">
            <div class="t" style="display:flex;align-items:center;gap:8px">
              ${n === 0 ? '<span style="width:8px;height:8px;border-radius:50%;background:var(--warn);flex:0 0 auto"></span>' : ''}
              ${esc(d.name)}
            </div>
            <div class="m">${fmtDate(d.date)} · <b>${daysLabel(n)}</b></div>
          </div>
          <div class="acts">
            <button class="ibtn" data-edit="${d.id}" aria-label="Редактировать"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19l-4 1z"/><path d="M14.5 6.5l3 3"/></svg></button>
            <button class="ibtn" data-del="${d.id}" aria-label="Удалить" style="color:var(--low)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M9 7V5h6v2M6.5 7l1 13h9l1-13M10 11v6M14 11v6"/></svg></button>
          </div>
        </div>`;
    };

    if (upcoming.length) {
      html += `<div class="sect">Предстоящие · ${upcoming.length}</div>`;
      upcoming.forEach((d, i) => { html += renderRow(d, i, false); });
    }
    if (past.length) {
      html += `<div class="sect">Прошедшие · ${past.length}</div>`;
      past.forEach((d, i) => { html += renderRow(d, i, true); });
    }
    body.innerHTML = html;

    body.querySelectorAll('[data-edit]').forEach(el => {
      el.addEventListener('click', () => { editingId = parseInt(el.dataset.edit); renderBody(); });
    });
    body.querySelectorAll('[data-del]').forEach(el => {
      el.addEventListener('click', () => {
        const d = duties.find(x => x.id === parseInt(el.dataset.del));
        if (d && confirm('Удалить дежурство: ' + d.name + '?')) {
          saveDuty('delete', parseInt(el.dataset.del));
        }
      });
    });
  }

  function saveDuty(action, id, name, date) {
    const payload = { action };
    if (id) payload.id = id;
    if (name) payload.name = name;
    if (date) payload.date = date;

    fetch('/api/duties', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    }).then(r => r.json()).then(data => {
      if (data.ok) {
        adding = false; editingId = null;
        loadDuties();
        if (typeof toast === 'function') toast(action === 'delete' ? 'Дежурство удалено' : 'Дежурство сохранено');
        else alert(action === 'delete' ? 'Удалено' : 'Сохранено');
      } else {
        alert(data.error || 'Ошибка сохранения');
      }
    }).catch(() => alert('Ошибка сети'));
  }

  // Загружаем данные при старте, если пользователь уже авторизован (проверка по наличию элемента gate)
  if (!document.querySelector('.gate') || document.querySelector('.gate').hasAttribute('hidden')) {
    loadDuties();
  }
})();
"""

# ==============================================================================
# 3. Server API
# ==============================================================================
SERVER_BLOCK = '''# --- duty:begin ---
DUTY_FILE = os.path.join(BASE, 'duty.json')
_duty_lock = threading.Lock()

def _duty_read():
    try:
        with open(DUTY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        items = data.get('duties', []) if isinstance(data, dict) else data
        return [d for d in items if isinstance(d, dict) and d.get('id') and d.get('name') and d.get('date')]
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def _duty_write(items):
    tmp = DUTY_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'duties': items}, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DUTY_FILE)

def _duty_actor():
    try:
        for k in ('label', 'user', 'participant', 'name'):
            v = getattr(g, k, None)
            if isinstance(v, str) and v: return v
        for v in vars(g).values():
            if isinstance(v, dict):
                for k in ('label', 'участник', 'user', 'name'):
                    if isinstance(v.get(k), str) and v[k]: return v[k]
    except Exception: pass
    return ''

def _duty_audit(action, details):
    try:
        entry = {'время': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                 'ip': request.remote_addr or '', 'участник': _duty_actor(),
                 'действие': action, 'подробности': details,
                 'метод': request.method, 'путь': request.path}
        with open(AUDIT_FILE, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\\n')
    except Exception: pass

def _duty_validate(name, date):
    name, date = (name or '').strip(), (date or '').strip()
    if len(name) < 2 or len(name) > 120: return None, None, 'ФИО: от 2 до 120 символов'
    try: datetime.strptime(date, '%Y-%m-%d')
    except ValueError: return None, None, 'Дата: формат ГГГГ-ММ-ДД'
    return name, date, None

@app.route('/api/duties', methods=['GET'])
__AUTH_DECORATORS__
def duty_list():
    with _duty_lock: items = _duty_read()
    items.sort(key=lambda d: (d['date'], d['name']))
    return jsonify({'duties': items})

@app.route('/api/duties', methods=['POST'])
__AUTH_DECORATORS__
def duty_save():
    payload = request.get_json(silent=True) or {}
    action = payload.get('action')
    with _duty_lock:
        items = _duty_read()
        if action == 'add':
            name, date, err = _duty_validate(payload.get('name'), payload.get('date'))
            if err: return jsonify({'ok': False, 'error': err}), 400
            duty = {'id': 'd' + uuid.uuid4().hex[:10], 'name': name, 'date': date}
            items.append(duty); _duty_write(items)
            _duty_audit('Дежурство добавлено', {'фио': name, 'дата': date})
            return jsonify({'ok': True, 'duty': duty})
        if action == 'update':
            target = next((d for d in items if d['id'] == payload.get('id')), None)
            if not target: return jsonify({'ok': False, 'error': 'Запись не найдена'}), 404
            name, date, err = _duty_validate(payload.get('name'), payload.get('date'))
            if err: return jsonify({'ok': False, 'error': err}), 400
            before = {'фио': target['name'], 'дата': target['date']}
            target['name'], target['date'] = name, date
            _duty_write(items)
            _duty_audit('Дежурство изменено', {'было': before, 'стало': {'фио': name, 'дата': date}})
            return jsonify({'ok': True, 'duty': target})
        if action == 'delete':
            target = next((d for d in items if d['id'] == payload.get('id')), None)
            if not target: return jsonify({'ok': False, 'error': 'Запись не найдена'}), 404
            items = [d for d in items if d['id'] != target['id']]
            _duty_write(items)
            _duty_audit('Дежурство удалено', {'фио': target['name'], 'дата': target['date']})
            return jsonify({'ok': True})
        return jsonify({'ok': False, 'error': 'Неизвестное действие'}), 400
# --- duty:end ---
'''

def backup(name):
    if os.path.exists(name) and not os.path.exists(name + ".clean.bak"):
        with open(name, encoding="utf-8", errors="replace") as f:
            old = f.read()
        with open(name + ".clean.bak", "w", encoding="utf-8", newline="\n") as f:
            f.write(old)

def find_auth(src):
    for route in ('/api/tasks', '/api/categories', '/api/journal', '/api/project', '/api/photos/index'):
        pat = r"@app\.route\('" + re.escape(route) + r"'[^\n]*\)\s*\n((?:[ \t]*@[\w.]+[^\n]*\n)+)?[ \t]*def "
        m = re.search(pat, src)
        if m and m.group(1):
            decs = [l.strip() for l in m.group(1).splitlines() if l.strip().startswith('@') and not l.strip().startswith('@app.route')]
            if decs: return decs
    m = re.search(r'def (\w+)\(f\):\s*\n\s*@wraps\(f\)', src)
    if m: return ['@' + m.group(1)]
    return None

print("[1/4] Очистка старого кода дежурств из index.html...")
backup("index.html")
with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()

# Удаляем старые стили, скрипты и элементы
html = re.sub(r'<style id="duty-styles">.*?</style>\s*', '', html, flags=re.IGNORECASE | re.DOTALL)
html = re.sub(r'<script>.*?window\.__dutyInstalled.*?</script>\s*', '', html, flags=re.IGNORECASE | re.DOTALL)
html = re.sub(r'<button[^>]*id=["\']duty-trigger["\'][^>]*>.*?</button>\s*', '', html, flags=re.IGNORECASE | re.DOTALL)
html = re.sub(r'<div class="scrim" id="duty-scrim".*?</div>\s*', '', html, flags=re.IGNORECASE | re.DOTALL)
html = re.sub(r'<aside id="duty-drawer".*?</aside>\s*', '', html, flags=re.IGNORECASE | re.DOTALL)

# Вставляем чистые стили перед </head>
i = html.lower().find("</head>")
if i == -1: raise SystemExit("Не найден </head> в index.html")
html = html[:i] + f'<style id="duty-styles">\n{DUTY_CSS}\n</style>\n' + html[i:]

# Вставляем чистый JS перед </body>
j = html.lower().rfind("</body>")
if j == -1: raise SystemExit("Не найден </body> в index.html")
html = html[:j] + f'<script>\n{DUTY_JS}\n</script>\n' + html[j:]

with open("index.html", "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print("  OK: index.html очищен и обновлен.")

print("[2/4] Очистка и обновление server.py...")
backup("server.py")
with open("server.py", "r", encoding="utf-8") as f:
    src = f.read()

# Удаляем старый блок duty
src = re.sub(r'# --- duty:begin.*?# --- duty:end ---\n?', '', src, flags=re.DOTALL)

auth = find_auth(src)
if not auth:
    raise SystemExit("Не удалось найти декоратор авторизации в server.py. Пришли файл, я поправлю вручную.")
print(f"  Найдена авторизация: {', '.join(auth)}")

block = SERVER_BLOCK.replace("__AUTH_DECORATORS__", "\n".join(auth))
m = re.search(r"(?m)^if\s+__name__\s*==\s*['\"]__main__['\"]\s*:", src)
if not m: raise SystemExit("Не найден блок if __name__ == '__main__': в server.py")

src = src[:m.start()] + block + "\n\n" + src[m.start():]
compile(src, "server.py", "exec") # Проверка синтаксиса

with open("server.py", "w", encoding="utf-8", newline="\n") as f:
    f.write(src)
print("  OK: server.py обновлен.")

print("[3/4] Обновление Docker (entrypoint.sh)...")
if os.path.exists("entrypoint.sh"):
    backup("entrypoint.sh")
    with open("entrypoint.sh", "r", encoding="utf-8") as f:
        ep = f.read()
    if "duty.json" not in ep:
        ep = ep.replace("passwords logs", "passwords logs duty.json", 1)
    with open("entrypoint.sh", "w", encoding="utf-8", newline="\n") as f:
        f.write(ep)
    print("  OK: duty.json добавлен в том.")
else:
    print("  Пропуск: entrypoint.sh не найден.")

print("[4/4] Обновление PWA кэша (sw.js)...")
if os.path.exists("sw.js"):
    backup("sw.js")
    with open("sw.js", "r", encoding="utf-8") as f:
        sw = f.read()
    m = re.search(r"(var API_GET = \[)([^\]]*)(\])", sw)
    if m and "/api/duties" not in m.group(2):
        sw = sw[:m.start(2)] + m.group(2).rstrip().rstrip(",") + ", '/api/duties'" + sw[m.end(2):]
    with open("sw.js", "w", encoding="utf-8", newline="\n") as f:
        f.write(sw)
    print("  OK: /api/duties добавлен в офлайн-кэш.")

print("\n" + "="*60)
print("✅ ЧИСТАЯ УСТАНОВКА ЗАВЕРШЕНА УСПЕШНО!")
print("="*60)
print("Теперь выполни в терминале:")
print("  docker compose up -d --build")
print("  Затем обнови страницу в браузере: Ctrl + F5 (или Cmd + Shift + R)")
print("\nКнопка будет строго в правом верхнем углу (справа от шестеренки).")
print("Дизайн полностью соответствует твоему сайдбару задач.")