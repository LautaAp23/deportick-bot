#!/usr/bin/env python3
"""Avisa por Telegram cuando aparecen entradas disponibles en un evento de Deportick."""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

EVENT_URL = os.environ.get("EVENT_URL", "https://www.deportick.com/event/bocajrsfinalca26")
SECTOR_FILTER = os.environ.get("SECTOR_FILTER", "BOCA").upper()
INTERVAL = max(20, int(os.environ.get("INTERVAL", "45")))
TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
STATE_FILE = os.environ.get("STATE_FILE", "state.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
MARKER = "App.bootstrapData("


def fetch_event():
    req = urllib.request.Request(EVENT_URL, headers={"User-Agent": UA, "Accept-Language": "es-AR"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    start = html.index(MARKER) + len(MARKER)
    data, _ = json.JSONDecoder().raw_decode(html[start:])
    return data["model"]["data"]


def available_rates(event):
    """Devuelve {clave: descripcion} de las tarifas con disponibilidad."""
    found = {}
    for show in event.get("shows", []):
        for sector in show.get("sectors", []):
            for rate in sector.get("rates", []):
                label = f"{sector.get('name', '')} / {rate.get('name', '')}"
                if SECTOR_FILTER and SECTOR_FILTER not in label.upper():
                    continue
                qty = rate.get("availability") or 0
                if rate.get("available") or qty > 0:
                    price = rate.get("price")
                    found[str(rate.get("id"))] = (
                        f"{rate.get('name')} - ${price:,.0f}".replace(",", ".")
                        + (f" (disp: {qty})" if qty else "")
                    )
    return found


def all_rates(event):
    return [
        f"{r.get('name')}: available={r.get('available')} availability={r.get('availability')}"
        for sh in event.get("shows", [])
        for s in sh.get("sectors", [])
        for r in s.get("rates", [])
    ]


def tg(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/{method}", data, timeout=30) as r:
        return json.load(r)


def send(text):
    print(time.strftime("%H:%M:%S"), text.replace("\n", " | "), flush=True)
    if TOKEN and CHAT_ID:
        tg("sendMessage", chat_id=CHAT_ID, text=text, disable_web_page_preview="true")


def run_once():
    """Una sola consulta, con estado en disco (para cron / GitHub Actions)."""
    try:
        with open(STATE_FILE) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    previous = state.get("available", {})
    event = fetch_event()
    current = available_rates(event)
    status = event.get("salesStatus")
    print(time.strftime("%H:%M:%S"), status, current or "sin cupo", flush=True)
    new = [v for k, v in current.items() if k not in previous]
    if new:
        send("HAY ENTRADAS DISPONIBLES\n" + "\n".join(new) + f"\n{EVENT_URL}")
    elif previous and not current:
        send("Se agotaron de nuevo.")
    elif state.get("status") and status != state["status"] and not current:
        send(f"Cambió el estado de venta: {state['status']} -> {status} (todavía sin cupo visible).\n{EVENT_URL}")
    with open(STATE_FILE, "w") as f:
        json.dump({"available": current, "status": status}, f)


def main():
    if "--chat-id" in sys.argv:
        for u in tg("getUpdates").get("result", []):
            chat = (u.get("message") or {}).get("chat")
            if chat:
                print(chat["id"], chat.get("username") or chat.get("title") or chat.get("first_name"))
        return
    if "--check" in sys.argv:
        event = fetch_event()
        print(event.get("name"), "-", event.get("salesStatus"))
        print("\n".join(all_rates(event)))
        print("Disponibles:", available_rates(event) or "ninguna")
        return
    if "--test" in sys.argv:
        if not (TOKEN and CHAT_ID):
            sys.exit("Falta TELEGRAM_TOKEN / TELEGRAM_CHAT_ID")
        return send("Mensaje de prueba: el bot de Deportick puede escribirte.")
    if "--once" in sys.argv:
        return run_once()
    if not (TOKEN and CHAT_ID):
        print("Falta TELEGRAM_TOKEN / TELEGRAM_CHAT_ID: solo se imprime por consola.", flush=True)

    send(f"Bot activo. Vigilando {EVENT_URL} cada {INTERVAL}s (filtro: {SECTOR_FILTER or 'todos'}).")
    previous, errors = {}, 0
    last_status, last_status_alert = None, 0.0
    while True:
        try:
            event = fetch_event()
            current = available_rates(event)
            status = event.get("salesStatus")
            if last_status and status != last_status and not current:
                # Señal débil: cambió el estado de venta pero todavía no hay cupo cargado.
                if time.time() - last_status_alert > 600:
                    send(f"Cambió el estado de venta: {last_status} -> {status} (todavía sin cupo visible).\n{EVENT_URL}")
                    last_status_alert = time.time()
            last_status = status
            if errors >= 10:
                send("La consulta a Deportick volvió a funcionar.")
            errors = 0
            new = [v for k, v in current.items() if k not in previous]
            if new:
                send("HAY ENTRADAS DISPONIBLES\n" + "\n".join(new) + f"\n{EVENT_URL}")
            elif previous and not current:
                send("Se agotaron de nuevo.")
            previous = current
        except Exception as e:  # noqa: BLE001
            errors += 1
            print(time.strftime("%H:%M:%S"), "error:", repr(e), flush=True)
            if errors == 10:
                try:
                    send(f"Atención: 10 errores seguidos consultando Deportick ({e!r}).")
                except Exception:  # noqa: BLE001
                    pass
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
