# ⭐ StarForge Casino — Telegram Mini App

Казино с уникальной механикой **Star Forge** (crash-game с кузней),
пополнением через **Telegram Stars** и выводом через **Telegram Gifts**.

---

## 🎮 Механика игры — Star Forge

Уникальный геймплей в духе crash-game, но с тематикой кузницы:

1. **Поставь звёзды** — выбери ставку от 1 до 1000 ⭐
2. **Выбери режим риска** — Мягкий (до 3×), Дерзкий (до 10×), Безумный (до 25×)
3. **Нажми КОВАТЬ** — множитель начинает расти
4. **Забери выигрыш** в любой момент — или потеряй всё при взрыве!

Визуализация: метеоритное поле и кузнечный камень 💎 → 🔥 → ⚡ → 💥

---

## 📁 Структура

```
tg-casino/
├── index.html    # Mini App (фронтенд)
├── bot.py        # Telegram Bot (бэкенд)
└── README.md
```

---

## 🚀 Запуск

### 1. Зарегистрируй бота у @BotFather

```
/newbot
/mybots → Выбери бота → Bot Settings → Menu Button → Configure Mini App URL
```

### 2. Установи зависимости

```bash
pip install python-telegram-bot==21.0 aiosqlite
```

### 3. Разверни Mini App (index.html)

Нужен HTTPS-хостинг. Варианты:
- **Vercel / Netlify** — бесплатно, просто загрузи index.html
- **GitHub Pages** — бесплатно
- **VPS** с Nginx + Certbot

### 4. Запусти бота

```bash
export BOT_TOKEN="твой_токен"
export WEBAPP_URL="https://твой-домен.com"
python bot.py
```

---

## 💳 Пополнение через Telegram Stars

В `bot.py` реализовано:

```python
# Создаём инвойс в Stars (XTR)
await ctx.bot.send_invoice(
    currency="XTR",        # Stars
    prices=[LabeledPrice("100 Stars", 100)],
    provider_token="",     # Пустой для Stars!
)
```

После успешной оплаты (`SUCCESSFUL_PAYMENT`) баланс зачисляется в БД.

**Пакеты:**
| Пакет     | Звёзды | Цена в Stars |
|-----------|--------|--------------|
| Стартовый | 100 ⭐ | 100 XTR      |
| Фаворит   | 500 ⭐ | 499 XTR      |
| Про       | 1000 ⭐| 990 XTR      |
| Легенда   | 5000 ⭐| 4900 XTR     |

---

## 🎁 Вывод через Telegram Gifts

```python
# Отправляем подарок пользователю
await ctx.bot.send_gift(
    user_id=user_id,
    gift_id="5170233102089322756",  # ID подарка из каталога TG
    text="Вывод из StarForge Casino!"
)
```

**Каталог подарков:**
| Подарок        | Стоимость |
|----------------|-----------|
| 🌸 Цветок      | 50 ⭐     |
| 🎂 Торт        | 150 ⭐    |
| 👑 Корона      | 300 ⭐    |
| 🏆 Кубок       | 1 000 ⭐  |
| 🔮 Кристал     | 5 000 ⭐  |

> ⚠️ Gift IDs нужно уточнить через `bot.getAvailableGifts()` API — они могут меняться

---

## 🔗 Связь Mini App с Бэкендом

В `index.html` добавь отправку результатов игры:

```javascript
// После окончания игры
if (tg.initDataUnsafe.query_id) {
  tg.sendData(JSON.stringify({
    action: 'game_result',
    bet: state.bet,
    multiplier: state.multiplier,
    result: 'win',
    win_amount: winAmount,
    query_id: tg.initDataUnsafe.query_id
  }));
}
```

Или через REST API (рекомендуется для веб-версии):

```javascript
await fetch('https://твой-api.com/game', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-Telegram-Init-Data': tg.initData  // для верификации
  },
  body: JSON.stringify({ bet, multiplier, result })
});
```

---

## ✅ Чеклист для продакшена

- [ ] Верификация `initData` на сервере (HMAC-SHA256)
- [ ] Rate limiting на ставки
- [ ] Антифрод: проверка баланса на сервере, не на клиенте
- [ ] Логирование всех транзакций
- [ ] Backup базы данных
- [ ] @BotFather → Enable Payments для Stars
- [ ] Проверить Gift IDs через `getAvailableGifts`
- [ ] Настроить webhook вместо polling для продакшена
