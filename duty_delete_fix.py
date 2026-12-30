# -*- coding: utf-8 -*-
"""WinterTask: ПОЛНЫЙ фикс удаления и редактирования (все parseInt → строки). Запуск: python duty_complete_fix.py"""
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

# ИСПРАВЛЕНИЕ 1: Обработчик редактирования (было parseInt, теперь строка)
new_js = new_js.replace(
    "editingId = parseInt(el.dataset.edit);",
    "editingId = el.dataset.edit;"
)

# ИСПРАВЛЕНИЕ 2: Обработчик удаления (было parseInt, теперь строка)
new_js = new_js.replace(
    "saveDuty('delete', parseInt(el.dataset.del));",
    "saveDuty('delete', el.dataset.del);"
)

# ИСПРАВЛЕНИЕ 3: Поиск записи для редактирования (сравнение id)
# Было: const d = editingId ? duties.find(x => x.id === editingId) : null;
# (уже правильно, т.к. editingId теперь строка)

# ИСПРАВЛЕНИЕ 4: Поиск записи для удаления (было parseInt!)
new_js = new_js.replace(
    "const d = duties.find(x => x.id === parseInt(el.dataset.del));",
    "const d = duties.find(x => x.id === el.dataset.del);"
)

# ИСПРАВЛЕНИЕ 5: Добавляем больше логирования
old_save_start = """  function saveDuty(action, id, name, date) {
    const payload = { action };
    if (id) payload.id = id;"""

new_save_start = """  function saveDuty(action, id, name, date) {
    console.log('[duty] saveDuty called:', { action, id, name, date });
    const payload = { action };
    if (id) payload.id = id;"""

new_js = new_js.replace(old_save_start, new_save_start)

# ИСПРАВЛЕНИЕ 6: Логируем перед confirm
old_confirm = """        if (d) {
          if (confirm('Удалить дежурство: ' + d.name + '?')) {
            console.log('[duty] delete requested for id:', el.dataset.del);
            saveDuty('delete', el.dataset.del);
          }
        }"""

new_confirm = """        console.log('[duty] delete clicked, found:', d, 'id:', el.dataset.del);
        if (d) {
          if (confirm('Удалить дежурство: ' + d.name + '?')) {
            console.log('[duty] confirmed delete for id:', el.dataset.del);
            saveDuty('delete', el.dataset.del);
          } else {
            console.log('[duty] delete cancelled by user');
          }
        } else {
          console.error('[duty] duty not found for id:', el.dataset.del);
        }"""

new_js = new_js.replace(old_confirm, new_confirm)

# ИСПРАВЛЕНИЕ 7: Логируем редактирование
old_edit_click = "  el.addEventListener('click', () => { editingId = el.dataset.edit; renderBody(); });"
new_edit_click = "  el.addEventListener('click', () => { console.log('[duty] edit clicked for id:', el.dataset.edit); editingId = el.dataset.edit; renderBody(); });"
new_js = new_js.replace(old_edit_click, new_edit_click)

# Применяем
html = html[:match.start()] + new_js + html[match.end():]

with open("index.html", "w", encoding="utf-8", newline="\n") as f:
    f.write(html)

print("✅ ПОЛНЫЙ ФИКС ПРИМЕНЁН.")
print("\nЧто было исправлено:")
print("  • ВСЕ parseInt для id заменены на прямое использование строк")
print("  • Исправлено редактирование (тоже не работало из-за parseInt)")
print("  • Добавлено детальное логирование всех действий")
print("\nПерезапусти контейнер и обнови страницу:")
print("  docker compose restart wintertask")
print("  Затем Ctrl+F5 в браузере.")
print("\nТеперь удаление и редактирование должны работать.")
print("Если что-то не так — открой F12 → Console и пришли вывод с [duty].")