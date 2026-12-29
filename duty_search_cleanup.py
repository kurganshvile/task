# -*- coding: utf-8 -*-
"""WinterTask: добавляем поиск по имени и кнопку 'Удалить все прошедшие'."""
import os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

if not os.path.exists("index.html") or not os.path.exists("server.py"):
    raise SystemExit("Нет файла index.html или server.py")

# ==============================================================================
# 1. Обновляем JS: добавляем поиск и кнопку удаления всех прошедших
# ==============================================================================
print("Читаем index.html...")
with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()

pattern = r'(<script>\s*\(function\(\)\s*\{.*?window\.__dutyInstalled.*?\}\)\(\);\s*</script>)'
match = re.search(pattern, html, re.DOTALL)
if not match:
    raise SystemExit("Не найден блок скрипта дежурств.")

old_js = match.group(1)
new_js = old_js

# 1.1. Добавляем переменную filterQuery
new_js = new_js.replace(
    'let filterMode = "upcoming"; // upcoming | past',
    'let filterMode = "upcoming"; // upcoming | past\n  let filterQuery = "";'
)

# 1.2. Добавляем поле поиска и кнопку удаления в шапку
old_drawer_html = '''      <div style="padding:10px 20px; border-bottom:1px solid var(--line); display:flex; gap:6px;">
        <button class="tchip" id="duty-filter-upcoming" data-filter="upcoming">Предстоящие</button>
        <button class="tchip" id="duty-filter-past" data-filter="past">Прошедшие</button>
      </div>'''

new_drawer_html = '''      <div style="padding:12px 20px; border-bottom:1px solid var(--line); display:flex; flex-direction:column; gap:10px;">
        <div style="display:flex; gap:6px;">
          <button class="tchip" id="duty-filter-upcoming" data-filter="upcoming">Предстоящие</button>
          <button class="tchip" id="duty-filter-past" data-filter="past">Прошедшие</button>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <input type="search" id="duty-search" class="search" placeholder="Поиск по ФИО..." style="flex:1; padding:9px 12px; border:1px solid var(--line); background:var(--bg); font-size:14px;">
          <button class="btn" id="duty-delete-all-past" style="display:none; padding:9px 14px; font-size:11px; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:var(--low);">Удалить все прошедшие</button>
        </div>
      </div>'''

new_js = new_js.replace(old_drawer_html, new_drawer_html)

# 1.3. Добавляем обработчики поиска и удаления всех прошедших
old_filter_handlers = """  // Обработчики фильтров
  function setFilter(mode) {
    filterMode = mode;
    document.querySelectorAll('#duty-filter-upcoming, #duty-filter-past').forEach(el => {
      el.classList.toggle('on', el.dataset.filter === mode);
    });
    renderBody();
  }
  $('duty-filter-upcoming').addEventListener('click', () => setFilter('upcoming'));
  $('duty-filter-past').addEventListener('click', () => setFilter('past'));"""

new_filter_handlers = """  // Обработчики фильтров
  function setFilter(mode) {
    filterMode = mode;
    document.querySelectorAll('#duty-filter-upcoming, #duty-filter-past').forEach(el => {
      el.classList.toggle('on', el.dataset.filter === mode);
    });
    // Показываем кнопку удаления только во вкладке "Прошедшие"
    $('duty-delete-all-past').style.display = mode === 'past' ? 'block' : 'none';
    renderBody();
  }
  $('duty-filter-upcoming').addEventListener('click', () => setFilter('upcoming'));
  $('duty-filter-past').addEventListener('click', () => setFilter('past'));

  // Обработчик поиска
  $('duty-search').addEventListener('input', e => {
    filterQuery = e.target.value.trim().toLowerCase();
    renderBody();
  });

  // Обработчик удаления всех прошедших
  $('duty-delete-all-past').addEventListener('click', () => {
    const today = todayStr();
    const pastCount = duties.filter(d => d.date < today).length;
    if (pastCount === 0) {
      alert('Нет прошедших дежурств для удаления');
      return;
    }
    if (confirm(`Удалить все прошедшие дежурства (${pastCount} шт.)? Это действие нельзя отменить.`)) {
      console.log('[duty] deleting all past duties');
      fetch('/api/duties', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ action: 'delete_all_past' })
      }).then(r => r.json()).then(data => {
        console.log('[duty] delete_all_past response:', data);
        if (data.ok) {
          loadDuties();
          if (typeof toast === 'function') toast(`Удалено дежурств: ${data.deleted}`);
          else alert(`Удалено: ${data.deleted}`);
        } else {
          alert(data.error || 'Ошибка удаления');
        }
      }).catch(err => {
        console.error('[duty] delete_all_past error:', err);
        alert('Ошибка сети: ' + err.message);
      });
    }
  });"""

new_js = new_js.replace(old_filter_handlers, new_filter_handlers)

# 1.4. Обновляем renderBody — учитываем filterQuery
old_render_start = """    const today = todayStr();
    const upcoming = duties.filter(d => d.date >= today).sort((a, b) => a.date.localeCompare(b.date) || a.name.localeCompare(b.name));
    const past = duties.filter(d => d.date < today).sort((a, b) => b.date.localeCompare(a.date) || a.name.localeCompare(b.name));"""

new_render_start = """    const today = todayStr();
    let upcoming = duties.filter(d => d.date >= today).sort((a, b) => a.date.localeCompare(b.date) || a.name.localeCompare(b.name));
    let past = duties.filter(d => d.date < today).sort((a, b) => b.date.localeCompare(a.date) || a.name.localeCompare(b.name));

    // Применяем фильтр по имени
    if (filterQuery) {
      upcoming = upcoming.filter(d => d.name.toLowerCase().includes(filterQuery));
      past = past.filter(d => d.name.toLowerCase().includes(filterQuery));
    }"""

new_js = new_js.replace(old_render_start, new_render_start)

# Применяем JS
html = html[:match.start()] + new_js + html[match.end():]

with open("index.html", "w", encoding="utf-8", newline="\n") as f:
    f.write(html)

print("  ✅ index.html обновлён")

# ==============================================================================
# 2. Обновляем server.py: добавляем action="delete_all_past"
# ==============================================================================
print("Читаем server.py...")
with open("server.py", "r", encoding="utf-8") as f:
    src = f.read()

# Находим блок duty_save и добавляем обработку delete_all_past
old_delete_block = """        if action == 'delete':
            target = next((d for d in items if d['id'] == payload.get('id')), None)
            if not target: return jsonify({'ok': False, 'error': 'Запись не найдена'}), 404
            items = [d for d in items if d['id'] != target['id']]
            _duty_write(items)
            _duty_audit('Дежурство удалено', {'фио': target['name'], 'дата': target['date']})
            return jsonify({'ok': True})"""

new_delete_block = """        if action == 'delete':
            target = next((d for d in items if d['id'] == payload.get('id')), None)
            if not target: return jsonify({'ok': False, 'error': 'Запись не найдена'}), 404
            items = [d for d in items if d['id'] != target['id']]
            _duty_write(items)
            _duty_audit('Дежурство удалено', {'фио': target['name'], 'дата': target['date']})
            return jsonify({'ok': True})
        if action == 'delete_all_past':
            today = datetime.now().strftime('%Y-%m-%d')
            past_items = [d for d in items if d['date'] < today]
            if not past_items:
                return jsonify({'ok': True, 'deleted': 0})
            items = [d for d in items if d['date'] >= today]
            _duty_write(items)
            _duty_audit('Удалены все прошедшие дежурства', {'количество': len(past_items)})
            return jsonify({'ok': True, 'deleted': len(past_items)})"""

if old_delete_block in src:
    src = src.replace(old_delete_block, new_delete_block)
    with open("server.py", "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("  ✅ server.py обновлён")
else:
    print("  ⚠️ Не удалось найти блок delete в server.py. Проверь вручную.")

print("\n" + "="*60)
print("✅ ГОТОВО!")
print("="*60)
print("\nЧто добавлено:")
print("  • Поле поиска по ФИО (работает в обеих вкладках)")
print("  • Кнопка 'Удалить все прошедшие' (появляется только во вкладке 'Прошедшие')")
print("  • Серверный эндпоинт для массового удаления прошедших дежурств")
print("\nПерезапусти контейнер и обнови страницу:")
print("  docker compose up -d --build")
print("  Затем Ctrl+F5 в браузере.")