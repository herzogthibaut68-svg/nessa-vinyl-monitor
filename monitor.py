import os
import json
import requests
import sys

# Configuration
URL = "https://vertigovinyl.com/collections/artist-nessa-barrett/products.json"
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
STATE_FILE = "state.json"

def send_telegram_message(text):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("Erreur : Les secrets Telegram ne sont pas configurés.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
    except Exception as e:
        print(f"Erreur d'envoi Telegram : {e}")

def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)

def main():
    # MODE TEST : Vérifier que Telegram fonctionne
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        send_telegram_message("✅ <b>TEST RÉUSSI</b> : Le bot Telegram et GitHub Actions sont correctement configurés et communiquent ensemble !")
        print("Message de test envoyé.")
        return

    try:
        headers = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15"}
        response = requests.get(URL, headers=headers, timeout=15)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"Erreur lors de la récupération des données du catalogue : {e}")
        # On quitte proprement sans erreur (exit code 0) pour ne pas faire échouer l'action sur une erreur réseau passagère
        sys.exit(0) 

    products = data.get("products", [])
    state = load_state()
    state_changed = False

    for product in products:
        title = product.get("title", "").lower()
        
        # Logique de détection : recherche large mais ciblée
        if "young forever" in title and "extended" in title:
            product_id = str(product.get("id"))
            handle = product.get("handle")
            product_url = f"https://vertigovinyl.com/products/{handle}"
            
            # Vérifie si au moins une variante est disponible
            is_available = any(variant.get("available", False) for variant in product.get("variants", []))
            
            # État précédent
            was_available = state.get(product_id, False)

            if is_available and not was_available:
                # ALERTE ! Nouveau restock ou première apparition en stock
                msg = (
                    "🚨 <b>NESSA BARRETT VINYL ALERT!</b> 🚨\n\n"
                    "Young Forever (Extended) semble être disponible !\n\n"
                    f"<b>Produit :</b> {product.get('title')}\n"
                    f"<b>Lien direct :</b> {product_url}"
                )
                send_telegram_message(msg)
                state[product_id] = True
                state_changed = True
                print(f"Alerte envoyée pour le produit : {product_url}")
                
            elif not is_available and was_available:
                # Le produit est de nouveau épuisé
                state[product_id] = False
                state_changed = True
                print(f"Produit épuisé : {product_url}")
            else:
                print(f"État inchangé pour : {title} (Disponible : {is_available})")

    if state_changed:
        save_state(state)
        print("État mis à jour avec succès.")
    else:
        print("Aucun changement d'état détecté.")

if __name__ == "__main__":
    main()
