import json
import os
import random
import time
import requests
from datetime import datetime

# --- CONFIGURAZIONE ---
CLIPCLOUD_API_KEY = os.environ.get("CLIPCLOUD_API_KEY")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

CITAZIONI_PATH = "citazioni.json"
USED_QUOTES_PATH = "used_quotes.json"

CLIPCLOUD_BASE_URL = "https://clipcloud.clipai.pro"


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_new_quote(citazioni, used_ids):
    disponibili = [c for c in citazioni if c["id"] not in used_ids]
    if not disponibili:
        raise Exception("Tutte le citazioni sono state usate! Aggiungine altre a citazioni.json.")
    return random.choice(disponibili)


def generate_image(prompt):
    """Chiama ClipCloud (POST + GET) e restituisce l'URL dell'immagine generata."""
    # FASE 1: richiesta di generazione
    post_url = f"{CLIPCLOUD_BASE_URL}/api/creation?apikey={CLIPCLOUD_API_KEY}"
    payload = {
        "prompt": prompt,
        "styleName": "FullHD-HQ-h",  # stile consigliato per prompt semplici
        "count": 1
    }
    headers = {"Content-Type": "application/json"}
    response = requests.post(post_url, json=payload, headers=headers)
    response.raise_for_status()
    data = response.json()

    if not data.get("success"):
        raise Exception(f"Errore nella richiesta di generazione: {data}")

    creation_id = data["creation_id"]
    print(f"Generazione avviata, creation_id: {creation_id}")

    # FASE 2: polling per ottenere il risultato
    get_url = f"{CLIPCLOUD_BASE_URL}/api/creation/{creation_id}?apikey={CLIPCLOUD_API_KEY}"
    for tentativo in range(10):  # massimo 10 tentativi
        time.sleep(3)  # attesa tra un tentativo e l'altro
        result = requests.get(get_url)
        result.raise_for_status()
        result_data = result.json()

        if result_data.get("success") and result_data.get("results"):
            # results è una lista di URL
            return result_data["results"][0]

        print(f"Immagine non ancora pronta (tentativo {tentativo + 1}/10): {result_data.get('message', '')}")

    raise Exception("Timeout: l'immagine non è stata generata entro il tempo massimo.")


def send_to_telegram(image_url, testo, fonte):
    """Invia immagine + testo al bot Telegram."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
    caption = f"Citazione: {testo}\n\nFonte: {fonte}\n\n(Qui potrai scrivere la tua didascalia per Instagram)"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "photo": image_url,
        "caption": caption
    }
    response = requests.post(url, data=payload)
    response.raise_for_status()
    print("Messaggio Telegram inviato.")


def main():
    citazioni = load_json(CITAZIONI_PATH)
    used_quotes = load_json(USED_QUOTES_PATH)

    used_ids = {q["id"] for q in used_quotes}

    citazione = get_new_quote(citazioni, used_ids)
    testo = citazione["testo"]
    fonte = citazione["fonte"]

    prompt = (
        "A majestic bronze or marble bust of Marcus Aurelius, the Stoic Roman emperor. "
        "Deep black background, dramatic chiaroscuro lighting, hyper-realistic, 8K. "
        "The subject is a contemplative statue."
    )

    print("Generazione immagine in corso...")
    image_url = generate_image(prompt)

    send_to_telegram(image_url, testo, fonte)

    used_quotes.append({
        "id": citazione["id"],
        "testo": testo,
        "data": datetime.now().isoformat()
    })
    save_json(USED_QUOTES_PATH, used_quotes)

    print("Processo completato.")


if __name__ == "__main__":
    main()
