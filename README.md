# Акбар: проекты на Python

## booking-bot — Telegram-бот для записи к мастеру
1. `pip install -r requirements.txt`
2. Создайте бота у @BotFather и получите токен. Свой ID узнайте у @userinfobot.
3. Windows: `set BOT_TOKEN=ваш_токен` и `set OWNER_ID=ваш_id`
   Linux/Mac: `export BOT_TOKEN=ваш_токен OWNER_ID=ваш_id`
4. `python bot.py`

Токен не храните в коде и не выкладывайте на GitHub.

## price-parser — парсер цен в Excel
1. `pip install -r requirements.txt`
2. `python parser.py 5` — соберёт 5 страниц каталога в файл `prices_ДАТА.xlsx`.

Пример работает на учебном сайте books.toscrape.com. Под сайт заказчика меняются адрес и селекторы в `parse_page`.
