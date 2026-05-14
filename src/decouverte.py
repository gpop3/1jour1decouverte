#!/usr/bin/env python3
"""
🧠 La Découverte du Jour
- Génère une découverte tech via Claude (Anthropic)
- Envoie sur WhatsApp via Twilio
- Ajoute au fichier Word cumulatif
"""

import os
import json
import schedule
import time
import re
from datetime import datetime
from pathlib import Path

import anthropic
from twilio.rest import Client
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

# ─── CONFIGURATION — lues depuis les variables d'environnement ────────────────

ANTHROPIC_API_KEY  = os.environ["ANTHROPIC_API_KEY"]
TWILIO_ACCOUNT_SID = os.environ["TWILIO_ACCOUNT_SID"]
TWILIO_AUTH_TOKEN  = os.environ["TWILIO_AUTH_TOKEN"]
TWILIO_FROM        = os.environ["TWILIO_FROM"]
WHATSAPP_TO        = os.environ["WHATSAPP_TO"]
HEURE_ENVOI        = os.environ.get("HEURE_ENVOI", "07:30")

# Stockage dans le volume Docker monté en /data
WORD_FILE_PATH = Path("/data/decouvertes_du_jour.docx")
HISTORY_FILE   = Path("/data/historique.json")

# ─── PROMPT ────────────────────────────────────────────────────────────────────

def build_prompt(concepts_deja_vus: list[str]) -> str:
    exclusions = "\n".join(f"- {c}" for c in concepts_deja_vus) if concepts_deja_vus else "Aucun pour l'instant."
    return f"""Tu es un mentor technique quotidien pour un développeur Java/Spring Boot qui veut progresser.
Génère UNE SEULE découverte du jour, en choisissant dans ces domaines (en rotation variée) :
Craftsmanship (clean code, SOLID, design patterns, TDD, refactoring, DDD, mutation testing,
property-based testing, ArchUnit, trunk-based development, Connascence, Object Calisthenics, legacy code),
Java (fonctionnalités récentes, API méconnues, astuces JVM, records, sealed classes, virtual threads),
Spring Boot (bonnes pratiques, configuration avancée, observabilité, sécurité, nouveautés),
Architecture (hexagonale, CQRS, event sourcing, microservices, Saga, Outbox, Circuit Breaker, Strangler Fig, ADR),
Angular (signals, standalone components, control flow, performance),
Cloud & DevOps (Azure, AWS, DNS, load balancing, mTLS, service mesh),
Observabilité (Datadog, distributed tracing, métriques, alerting),
Docker (Dockerfile, multi-stage builds, distroless, sécurité),
Kubernetes (Pods, Deployments, HPA, Helm, RBAC, health probes),
Sécurité (OWASP Top 10, JWT, Vault),
Performance (profiling JVM, N+1, cache strategies),
Git avancé (rebase interactif, bisect, worktrees),
Developer Experience (dev containers, automatisation locale),
IA dans le dev (prompt engineering, GitHub Copilot, LLM dans une app).

Concepts déjà couverts à NE PAS répéter :
{exclusions}

Réponds UNIQUEMENT avec ce format JSON (sans markdown, sans backticks) :
{{
  "concept": "Nom court du concept",
  "domaine": "Domaine (ex: Java, Architecture, Docker...)",
  "accroche": "Une phrase accrocheuse",
  "pourquoi": "Pourquoi c'est méconnu ou mal utilisé (2-3 phrases)",
  "essentiel": "L'essentiel à comprendre (3-4 phrases claires)",
  "exemple": "Exemple de code ou cas réel (code inclus si pertinent)",
  "benefice": "Ce que ça change au quotidien (2-3 phrases)",
  "ressource": "Un mot-clé ou ressource pour aller plus loin"
}}"""

# ─── GÉNÉRATION VIA CLAUDE ─────────────────────────────────────────────────────

def generer_decouverte(concepts_deja_vus: list[str]) -> dict:
    print("🤖 Appel à Claude...")
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": build_prompt(concepts_deja_vus)}]
    )
    raw = message.content[0].text.strip()
    raw = re.sub(r"```json|```", "", raw).strip()
    return json.loads(raw)

# ─── ENVOI WHATSAPP ────────────────────────────────────────────────────────────

def envoyer_whatsapp(decouverte: dict):
    print("📱 Envoi WhatsApp...")
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    date_str = datetime.now().strftime("%d/%m/%Y")

    def t(text, n):
        return text if len(text) <= n else text[:n].rsplit(' ', 1)[0] + "…"

    message = f"""🧠 *Découverte du Jour — {date_str}*
_{decouverte['domaine']}_

📌 *{decouverte['concept']}*
{t(decouverte['accroche'], 120)}

🤔 {t(decouverte['pourquoi'], 220)}

💡 {t(decouverte['essentiel'], 280)}

🚀 {t(decouverte['benefice'], 200)}

🔗 {t(decouverte['ressource'], 120)}"""

    # Filet de sécurité
    if len(message) > 1590:
        message = message[:1590] + "…"

    client.messages.create(from_=TWILIO_FROM, to=WHATSAPP_TO, body=message)
    print("✅ WhatsApp envoyé !")

# ─── MISE À JOUR DU WORD ────────────────────────────────────────────────────────

def ajouter_au_word(decouverte: dict):
    print("📝 Mise à jour du fichier Word...")
    WORD_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)

    if WORD_FILE_PATH.exists():
        doc = Document(str(WORD_FILE_PATH))
    else:
        doc = Document()
        titre = doc.add_paragraph()
        titre.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = titre.add_run("🧠 La Découverte du Jour")
        run.bold = True
        run.font.size = Pt(28)
        run.font.color.rgb = RGBColor(0x1E, 0x4D, 0x8C)
        doc.add_page_break()

    date_str = datetime.now().strftime("%d %B %Y")

    sep = doc.add_paragraph()
    sep.add_run("─" * 60).font.color.rgb = RGBColor(0x1E, 0x4D, 0x8C)

    meta = doc.add_paragraph()
    r = meta.add_run(f"{date_str}  ·  {decouverte['domaine']}")
    r.italic = True
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    h = doc.add_heading(f"📌  {decouverte['concept']}", level=1)
    h.runs[0].font.color.rgb = RGBColor(0x1E, 0x4D, 0x8C)

    acc = doc.add_paragraph()
    acc.add_run(decouverte['accroche']).italic = True

    def section(emoji, label, contenu):
        p = doc.add_paragraph()
        r = p.add_run(f"{emoji}  {label}")
        r.bold = True
        r.font.color.rgb = RGBColor(0x1E, 0x4D, 0x8C)
        body = doc.add_paragraph(contenu)
        body.paragraph_format.left_indent = Inches(0.3)
        body.runs[0].font.size = Pt(10)

    section("🤔", "Pourquoi c'est méconnu", decouverte['pourquoi'])
    section("💡", "L'essentiel", decouverte['essentiel'])
    section("🔧", "Exemple", decouverte['exemple'])
    section("🚀", "Ce que ça change", decouverte['benefice'])
    section("🔗", "Pour aller plus loin", decouverte['ressource'])

    doc.add_paragraph()
    doc.save(str(WORD_FILE_PATH))
    print(f"✅ Word mis à jour : {WORD_FILE_PATH}")

# ─── HISTORIQUE ─────────────────────────────────────────────────────────────────

def charger_historique() -> list[str]:
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE) as f:
            return json.load(f)
    return []

def sauvegarder_historique(historique: list[str], nouveau_concept: str):
    historique.append(nouveau_concept)
    with open(HISTORY_FILE, "w") as f:
        json.dump(historique, f, ensure_ascii=False, indent=2)

# ─── JOB PRINCIPAL ──────────────────────────────────────────────────────────────

def job():
    print(f"\n{'='*50}")
    print(f"🚀 Lancement — {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    print(f"{'='*50}")
    try:
        historique = charger_historique()
        decouverte = generer_decouverte(historique)
        print(f"📚 Concept : {decouverte['concept']}")
        envoyer_whatsapp(decouverte)
        ajouter_au_word(decouverte)
        sauvegarder_historique(historique, decouverte['concept'])
        print("🎉 Succès !\n")
    except Exception as e:
        print(f"❌ Erreur : {e}")
        raise

# ─── MAIN ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    print("DEBUG: Le script vient de démarrer !")
    if "--test" in sys.argv:
        print("🧪 Mode test — exécution immédiate")
        job()
    else:
        print(f"⏰ Scheduler démarré — envoi quotidien à {HEURE_ENVOI}")
        schedule.every().day.at(HEURE_ENVOI).do(job)
        while True:
            schedule.run_pending()
            time.sleep(60)