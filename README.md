# deportick-bot

Avisa por Telegram cuando aparecen entradas (remanentes) en un evento de Deportick.
Solo usa la librería estándar de Python 3.8+.

## Telegram

1. Hablale a @BotFather, mandá `/newbot` y copiá el token.
2. Mandale cualquier mensaje a tu bot nuevo.
3. Abrí `https://api.telegram.org/bot<TOKEN>/getUpdates` y copiá el número de `"chat":{"id":...}`
   (o corré `TELEGRAM_TOKEN=xxx python3 bot.py --chat-id`).

## GitHub Actions

1. En el repo: Settings > Secrets and variables > Actions > New repository secret.
   Cargá `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID`.
2. Actions > "Revisar entradas" > Run workflow, tildando el mensaje de prueba.
3. Después corre solo cada ~5 minutos (GitHub puede demorar los cron).

Avisa solo cuando cambia algo: aparece cupo, se agota de nuevo o cambia el estado de venta.
GitHub desactiva los cron de repos sin actividad por 60 días; cuando pase el partido, desactivá el workflow.

## Local

`TELEGRAM_TOKEN=xxx TELEGRAM_CHAT_ID=123 python3 bot.py` revisa cada 45 s sin parar.
`python3 bot.py --check` muestra el estado actual sin mandar nada.

Opcionales: `EVENT_URL`, `SECTOR_FILTER` (default `BOCA`), `INTERVAL` (segundos, mínimo 20).
