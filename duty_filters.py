# -*- coding: utf-8 -*-
"""WinterTask: убираем badge, добавляем фильтры, скрываем прошедшие по умолчанию."""
import os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

if not os.path.exists("index.html"):
    raise SystemExit("Нет файла index.html")

print("Читаем index.html...")
with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()

# Находим блок скрипта
pattern = r'(<script>\s*\(function\(\)\s*\{.*?window\.__dutyInstalled.*?\}\)\(\);\s*</script>)'
match = re.search(pattern, html, re.DOTALL)
if not match:
    raise SystemExit("Не найден блок скрипта дежурств.")

old_js = match.group(1)
new_js = old_js

# 1. Убираем badge из HTML кнопки
new_js = new_js.replace(
    '''btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.4"/><path d="M5.5 19.5c.8-3.6 3.4-5.4 6.5-5.4s5.7 1.8 6.5 5.4"/></svg><span id="duty-badge"></span>`;''',
    '''btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.4"/><path d="M5.5 19.5c.8-3.6 3.4-5.4 6.5-5.4s5.7 1.8 6.5 5.4"/></svg>`;'''
)

# 2. Добавляем переменную filterMode
new_js = new_js.replace(
    'let duties = [];\n  let editingId = null;\n  let adding = false;',
    'let duties = [];\n  let editingId = null;\n  let adding = false;\n  let filterMode = "upcoming"; // upcoming | past'
)

# 3. Убираем updateBadge() и её вызовы
new_js = re.sub(
    r'\s*function updateBadge\(\) \{[\s\S]*?\n  \}\n',
    '\n',
    new_js,
    count=1
)
new_js = new_js.replace('updateBadge();\n      renderBody();', 'renderBody();')
new_js = new_js.replace('updateBadge();', '')

# 4. Убираем title с badge-информацией (оставляем простой)
new_js = new_js.replace(
    "    $('duty-trigger').title = 'График: ' + next.name + ' (' + daysLabel(n).toLowerCase() + ')';",
    "    $('duty-trigger').title = 'График дежурств';"
)
# На случай если updateBadge уже удалён, но title остался — подчищаем
new_js = re.sub(r"\s*\$\('duty-trigger'\)\.title = [^;]+;\n", "\n", new_js)

# 5. Добавляем фильтры в шапку drawer (перед drawer-body)
old_drawer_html = '''    <aside id="duty-drawer" role="dialog" aria-modal="true" aria-label="График дежурств">
      <div class="drawer-head">
        <h2>График дежурств</h2>
        <button class="ibtn" id="duty-close" aria-label="Закрыть">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12"/></svg>
        </button>
      </div>
      <div class="drawer-body" id="duty-body" style="flex:1; overflow-y:auto; padding:18px 20px 44px;"></div>'''

new_drawer_html = '''    <aside id="duty-drawer" role="dialog" aria-modal="true" aria-label="График дежурств">
      <div class="drawer-head">
        <h2>График дежурств</h2>
        <button class="ibtn" id="duty-close" aria-label="Закрыть">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12"/></svg>
        </button>
      </div>
      <div style="padding:10px 20px; border-bottom:1px solid var(--line); display:flex; gap:6px;">
        <button class="tchip" id="duty-filter-upcoming" data-filter="upcoming">Предстоящие</button>
        <button class="tchip" id="duty-filter-past" data-filter="past">Прошедшие</button>
      </div>
      <div class="drawer-body" id="duty-body" style="flex:1; overflow-y:auto; padding:18px 20px 44px;"></div>'''

new_js = new_js.replace(old_drawer_html, new_drawer_html)

# 6. Добавляем обработчики фильтров после обработчиков drawer
old_add_btn_handler = "  $('duty-add-btn').addEventListener('click', () => { editingId = null; adding = true; renderBody(); });"
new_add_btn_handler = """  $('duty-add-btn').addEventListener('click', () => { editingId = null; adding = true; renderBody(); });

  // Обработчики фильтров
  function setFilter(mode) {
    filterMode = mode;
    document.querySelectorAll('#duty-filter-upcoming, #duty-filter-past').forEach(el => {
      el.classList.toggle('on', el.dataset.filter === mode);
    });
    renderBody();
  }
  $('duty-filter-upcoming').addEventListener('click', () => setFilter('upcoming'));
  $('duty-filter-past').addEventListener('click', () => setFilter('past'));"""

new_js = new_js.replace(old_add_btn_handler, new_add_btn_handler)

# 7. При открытии drawer — ставим фильтр "Предстоящие" по умолчанию
old_open = """  function openDrawer() {
    $('duty-scrim').classList.add('show');
    $('duty-drawer').classList.add('show');
    document.body.classList.add('locked');
    loadDuties();
  }"""
new_open = """  function openDrawer() {
    $('duty-scrim').classList.add('show');
    $('duty-drawer').classList.add('show');
    document.body.classList.add('locked');
    setFilter('upcoming');
    loadDuties();
  }"""
new_js = new_js.replace(old_open, new_open)

# 8. Переписываем renderBody — по умолчанию только предстоящие, прошедшие — в отдельной вкладке
old_render = """  function renderBody() {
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
    body.innerHTML = html;"""

new_render = """  function renderBody() {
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

    const renderRow = (d, i) => {
      const n = daysUntil(d.date);
      return `
        <div class="mrow" style="animation:rise .3s both;animation-delay:${i * 24}ms">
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

    let html = '';
    if (filterMode === 'upcoming') {
      if (upcoming.length) {
        html += `<div class="sect">Предстоящие · ${upcoming.length}</div>`;
        upcoming.forEach((d, i) => { html += renderRow(d, i); });
      } else {
        html += '<div class="empty" style="padding:40px 10px;text-align:center;color:var(--muted)"><p>Предстоящих дежурств нет.<br>Добавьте новое через кнопку ниже.</p></div>';
      }
    } else {
      if (past.length) {
        html += `<div class="sect">Прошедшие · ${past.length}</div>`;
        past.forEach((d, i) => { html += renderRow(d, i); });
      } else {
        html += '<div class="empty" style="padding:40px 10px;text-align:center;color:var(--muted)"><p>Прошедших дежурств нет.</p></div>';
      }
    }
    body.innerHTML = html;"""

new_js = new_js.replace(old_render, new_render)

# Применяем
html = html[:match.start()] + new_js + html[match.end():]

# 9. Убираем CSS для badge (опционально, для чистоты)
html = re.sub(
    r'#duty-badge\s*\{[^}]*\}\s*#duty-badge\.show\s*\{[^}]*\}\s*#duty-badge\.today\s*\{[^}]*\}\s*',
    '',
    html
)

with open("index.html", "w", encoding="utf-8", newline="\n") as f:
    f.write(html)

print("✅ Готово!")
print("\nЧто изменено:")
print("  • Убран счётчик (badge) с иконки графика")
print("  • Добавлены фильтры 'Предстоящие' / 'Прошедшие' в шапку сайдбара")
print("  • По умолчанию показываются только предстоящие дежурства")
print("  • Прошедшие — во вкладке 'Прошедшие'")
print("\nПерезапусти контейнер и обнови страницу:")
print("  docker compose restart wintertask")
print("  Затем Ctrl+F5 в браузере.")