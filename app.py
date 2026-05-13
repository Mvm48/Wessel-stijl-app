import streamlit as st
import google.generativeai as genai
from PIL import Image
import requests
import io
import os
import json
from dotenv import load_dotenv
from prompts import SYSTEEM_PROMPT

load_dotenv()

# --- Configuratie ---
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
HF_TOKEN = os.getenv("HF_TOKEN")

# --- Pagina-instellingen ---
st.set_page_config(
    page_title="Wessel's Stijlapp",
    page_icon="👔",
    layout="centered"
)

st.markdown("""
<style>
    .stApp { background-color: #f8f5f0; }
    .kleur-chip {
        display: inline-block;
        padding: 5px 14px;
        border-radius: 20px;
        margin: 4px;
        font-size: 14px;
        color: white;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


# --- Hulpfuncties ---

def analyseer_foto(afbeelding: Image.Image) -> dict:
    """Stuur foto naar Gemini en krijg gestructureerde JSON terug."""
    model = genai.GenerativeModel("gemini-2.0-flash")
    antwoord = model.generate_content([SYSTEEM_PROMPT, afbeelding])

    tekst = antwoord.text.strip()
    # Verwijder eventuele markdown-opmaak (```json ... ```)
    if "```" in tekst:
        tekst = tekst.split("```")[1]
        if tekst.startswith("json"):
            tekst = tekst[4:]

    return json.loads(tekst.strip())


def genereer_outfit(seizoentype: str, kleur: str) -> bytes | None:
    """Vraag HuggingFace om een outfit flat lay te genereren."""
    API_URL = (
        "https://api-inference.huggingface.co/models/"
        "stabilityai/stable-diffusion-xl-base-1.0"
    )
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}

    vertaling = {"Lente": "spring", "Zomer": "summer", "Herfst": "autumn", "Winter": "winter"}
    seizoen_en = vertaling.get(seizoentype, "autumn")

    prompt = (
        f"Professional men's outfit flat lay on clean white background, "
        f"{kleur} color palette, {seizoen_en} fashion style, "
        f"shirt and trousers and shoes arranged neatly, "
        f"studio photography, high quality, photorealistic"
    )

    try:
        response = requests.post(
            API_URL,
            headers=headers,
            json={"inputs": prompt},
            timeout=60
        )
        if response.status_code == 200:
            return response.content
    except requests.RequestException:
        pass

    return None


def kleur_chip(naam: str, goed: bool) -> None:
    """Toont een gekleurde tag met de kleurnaam."""
    kleur = "#27ae60" if goed else "#c0392b"
    icoon = "✓" if goed else "✗"
    st.markdown(
        f'<span class="kleur-chip" style="background:{kleur}">{icoon} {naam}</span>',
        unsafe_allow_html=True
    )


def kleur_naar_hex(naam: str) -> str:
    """Vertaalt een Nederlandse kleurnaam naar een hex-kleurcode (voor fallback)."""
    tabel = {
        "navy": "#1a3a5c", "marineblauw": "#1a3a5c", "blauw": "#2980b9",
        "lichtblauw": "#5dade2", "groen": "#27ae60", "olijfgroen": "#6b7c3a",
        "camel": "#c19a6b", "beige": "#d4bc8d", "zand": "#c8b87c",
        "grijs": "#7f8c8d", "antraciet": "#2c3e50", "zwart": "#1a1a1a",
        "wit": "#ecf0f1", "bordeaux": "#6d1f2e", "rood": "#c0392b",
        "bruin": "#6d4c41", "taupe": "#b0a090", "mosterd": "#c7a700",
        "terracotta": "#c0674a", "roest": "#b7410e",
    }
    return tabel.get(naam.lower(), "#7f8c8d")


# --- Interface ---

st.title("👔 Jouw persoonlijke stijlassistent")
st.markdown("---")

st.subheader("Hoi Wessel, geef me maar een foto van je gezicht.")
st.caption("📸 Zorg dat je gezicht goed verlicht is en duidelijk in beeld is.")

foto = st.file_uploader(
    label="Klik hier om een foto te kiezen",
    type=["jpg", "jpeg", "png"],
    label_visibility="collapsed"
)

if foto is not None:
    afbeelding = Image.open(foto)

    col_foto, col_uitleg = st.columns([1, 2])

    with col_foto:
        st.image(afbeelding, caption="Jouw foto", width=220)

    with col_uitleg:
        with st.spinner("Even goed kijken... 🔍"):
            try:
                resultaat = analyseer_foto(afbeelding)
            except json.JSONDecodeError:
                st.error("Er ging iets mis bij het verwerken. Probeer het nog eens.")
                st.stop()
            except Exception as fout:
                st.error(f"Onverwachte fout: {fout}")
                st.stop()

        if not resultaat.get("foto_ok"):
            st.warning("⚠️ " + resultaat.get(
                "reden_afwijzing",
                "Deze foto werkt helaas niet. Kun jij een nieuwe proberen?"
            ))
            st.stop()

        # Foto is goed: toon kleurtype
        seizoentype = resultaat.get("seizoentype", "")
        emoji_tabel = {"Lente": "🌸", "Zomer": "☀️", "Herfst": "🍂", "Winter": "❄️"}
        emoji = emoji_tabel.get(seizoentype, "🎨")

        st.success(f"{emoji} **Jouw kleurtype: {seizoentype}**")
        st.write(resultaat.get("uitleg", ""))

    # --- Kleurenadvies ---
    st.markdown("---")
    col_goed, col_slecht = st.columns(2)

    with col_goed:
        st.markdown("**✅ Kleuren die bij jou passen:**")
        for kleur in resultaat.get("beste_kleuren", []):
            kleur_chip(kleur, goed=True)

    with col_slecht:
        st.markdown("**❌ Kleuren beter vermijden:**")
        for kleur in resultaat.get("kleuren_vermijden", []):
            kleur_chip(kleur, goed=False)

    # --- Outfit generatie ---
    st.markdown("---")
    st.subheader("👕 Outfit-ideeën voor jou")
    st.caption("Gebaseerd op jouw kleuren. Genereren duurt zo'n 20-40 seconden.")

    if st.button("🎨 Genereer outfit-ideeën"):
        beste_drie = resultaat.get("beste_kleuren", [])[:3]
        cols = st.columns(len(beste_drie))

        for i, kleur in enumerate(beste_drie):
            with cols[i]:
                with st.spinner(f"Outfit {i + 1} maken..."):
                    outfit_bytes = genereer_outfit(seizoentype, kleur)

                if outfit_bytes:
                    outfit_img = Image.open(io.BytesIO(outfit_bytes))
                    st.image(outfit_img, caption=f"Outfit: {kleur}", use_container_width=True)
                else:
                    # Fallback: toon een kleurvlak als generatie mislukt
                    hex_kleur = kleur_naar_hex(kleur)
                    st.markdown(
                        f"<div style='background:{hex_kleur};height:200px;"
                        f"border-radius:12px;display:flex;align-items:center;"
                        f"justify-content:center;color:white;font-size:16px;"
                        f"font-weight:bold'>{kleur}</div>",
                        unsafe_allow_html=True
                    )
                    st.caption(f"Draag {kleur} tinten 👆")

else:
    st.info("📤 Upload hierboven een foto om te beginnen.")
