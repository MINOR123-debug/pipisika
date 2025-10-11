Деплой на Render (шаги)

1) Подготовка репозитория

- Инициализируйте git в папке проекта, если ещё не сделано:

  git init
  git add .
  git commit -m "Initial commit for Render deployment"

- Создайте репозиторий на GitHub и запушьте ветку main/master:

  git remote add origin https://github.com/<your-username>/<your-repo>.git
  git branch -M main
  git push -u origin main

2) Настройка Render

- Войдите в Render и создайте новый Web Service.
- Выберите 'Connect a repository' и укажите ваш GitHub репозиторий.
- В `Environment` выберите `Python`.
- В `Build Command` уже настроен в `render.yaml`:

  python -m pip install --upgrade pip setuptools wheel && pip install --no-cache-dir -r requirements.txt

- В `Start Command` оставьте `python main.py`.
- Добавьте переменные окружения через Render Dashboard (например, `BOT_TOKEN`, `DATABASE_URL`, `PAYMENT_PROVIDER_TOKEN`).

3) Проверка локально (рекомендуется)

- Создайте виртуальное окружение и активируйте его (Windows PowerShell):

  python -m venv .venv
  .\.venv\Scripts\Activate.ps1

- Установите зависимости и обновите pip/setuptools/wheel:

  python -m pip install --upgrade pip setuptools wheel
  pip install -r requirements.txt

- Создайте `.env` на основе `.env.example` и заполните значения.
- Запустите бота локально:

  python main.py

4) Траблшутинг сборки

- Если сборка на Render падает с ошибкой в процессе подготовки wheel (например, KeyError "__version__"), выполните локально:

  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install --upgrade pip setuptools wheel build
  pip install -r requirements.txt -v --no-cache-dir

- Посмотрите, какой пакет вызывает ошибку — обычно лог pip укажет имя пакета и traceback. Затем можно попробовать:
  - Зафиксировать более старую/устойчивую версию проблемного пакета в `requirements.txt`.
  - Убрать проблемный пакет, если он не нужен, или заменить аналогом.

5) Безопасность

- Никогда не храните секреты в репозитории. Используйте Render Dashboard для переменных окружения.
- Добавил `.env.example` и `.gitignore` — скопируйте `.env.example` -> `.env` и заполните токены локально.

6) Готово

- После пуша Render автоматически запустит билд и деплой. Если понадоблюсь — могу помочь проанализировать логи и исправить ошибки сборки.
