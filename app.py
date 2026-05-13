import streamlit as st
from google import genai
from google.genai import types
from PIL import Image
import requests
import io
import os
import json
from dotenv import load_dotenv
from prompts import SYSTEEM_PROMPT

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
HF_TOKEN = os.getenv("HF_TOKEN")

st.set_page_config(
    page_title="Wessel's Stijlapp",
    page_icon="👔",
    layout="centered"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600&family=Inter:wght@300;400;500&display=swap');

    /* Achtergrond en basis */
    .stApp {
        background-color: #F7F5F2;
        font-family: 'Inter', sans-serif;
    }

    /* Verberg standaard Streamlit-header */
    header[data-testid="stHeader"] { background: transparent; }

    /* Hero-blok bovenaan */
    .hero {
        background: linear-gradient(135deg, #1B2B4B 0%, #2E4A7A 100%);
        border-radius: 20px;
        padding: 48px 40px;
        text-align: center;
        margin-bottom: 32px;
    }
    .hero h1 {
        font-family: 'Playfair Display', serif;
        color: #C9A96E;
        font-size: 2.4rem;
        margin: 0 0 8px 0;
    }
    .hero p {
        color: #D0D8E8;
        font-size: 1rem;
        margin: 0;
        font-weight: 300;
    }

    /* Kaarten */
    .kaart {
        background: white;
        border-radius: 16px;
        padding: 28px;
        box-shadow: 0 4px 24px rgba(0,0,0,0.07);
        margin-bottom: 20px;
    }
    .kaart h3 {
        font-family: 'Playfair Display', serif;
        color: #1B2B4B;
        margin: 0 0 16px 0;
        font-size: 1.3rem;
    }

    /* Seizoen-badge */
    .seizoen-badge {
        display: inline-block;
        background: linear-gradient(135deg, #C9A96E, #E8C98A);
        color: #1B2B4B;
        font-weight: 600;
        font-size: 1.1rem;
        padding: 10px 24px;
        border-radius: 50px;
        margin-bottom: 16px;
    }

    /* Kleur-chips */
    .chip-goed {
        display: inline-block;
        padding: 6px 16px;
        border-radius: 50px;
        margin: 4px;
        font-size: 0.85rem;
        font-weight: 500;
        background: #E8F5EE;
        color: #1A6B3C;
        border: 1.5px solid #A8D9BB;
    }
    .chip-slecht {
        display: inline-block;
        padding: 6px 16px;
        border-radius: 50px;
        margin: 4px;
        font-size: 0.85rem;
        font-weight: 500;
        background: #FDECEA;
        color: #8B1A1A;
        border: 1.5px solid #F5B7B1;
    }

    /* Upload-zone */
    [data-testid="stFileUploader"] {
        background: white;
        border: 2px dashed #C9A96E;
        border-radius: 16px;
        padding: 20px;
    }

    /* Knop */
    .stButton > button {
        background: linear-gradient(135deg, #1B2B4B, #2E4A7A);
        color: white;
        border: none;
        border-radius: 50px;
        padding: 14px 36px;
        font-size: 1rem;
        font-weight: 500;
        width: 100%;
        transition: opacity 0.2s;
        font-family: 'Inter', sans-serif;
    }
    .stButton > button:hover { opacity: 0.85; }

    /* Divider */
    hr { border: none; border-top: 1px solid #E8E4DF; margin: 28px 0; }

    /* Sectie-label */
    .label {
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: #8A7E72;
        margin-bottom: 10px;
    }

    /* Foto in ronde kader */
    .foto-kader img {
        border-radius: 16px;
        box-shadow: 0 8px 32px rgba(0,0,0,0.12);
    }

    /* Outfit-kaart */
    .outfit-label {
        text-align: center;
        font-size: 0.85rem;
        color: #6B6B6B;
        margin-top: 8px;
        font-style: italic;
    }
</style>
""", unsafe_allow_html=True)


# --- Hulpfuncties ---

def analyseer_foto(afbeelding: Image.Image) -> dict:
    buf = io.BytesIO()
    afbeelding.save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            SYSTEEM_PROMPT,
            types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
        ]
    )

    tekst = response.text.strip()
    if "```" in tekst:
        tekst = tekst.split("```")[1]
        if tekst.startswith("json"):
            tekst = tekst[4:]

    return json.loads(tekst.strip())


def genereer_outfit(seizoentype: str, kleur: str) -> bytes | None:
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


def kleur_naar_hex(naam: str) -> str:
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


# --- Hero ---
st.markdown("""
<div class="hero">
    <h1>Jouw persoonlijke stijlassistent</h1>
    <p>Upload een foto en ontdek welke kleuren en outfits bij jou passen</p>
</div>
""", unsafe_allow_html=True)

# --- Upload ---
st.markdown('<div class="kaart">', unsafe_allow_html=True)
st.markdown('<div class="label">📸 Stap 1 — Jouw foto</div>', unsafe_allow_html=True)
st.markdown("**Hoi Wessel, geef me maar een foto van je gezicht.**")
st.caption("Zorg dat je gezicht goed verlicht is en duidelijk in beeld staat.")

foto = st.file_uploader(
    label="Klik hier om een foto te kiezen",
    type=["jpg", "jpeg", "png"],
    label_visibility="collapsed"
)
st.markdown('</div>', unsafe_allow_html=True)


if foto is not None:
    afbeelding = Image.open(foto)

    col_foto, col_analyse = st.columns([1, 2], gap="large")

    with col_foto:
        st.image(afbeelding, caption="Jouw foto", use_container_width=True)

    with col_analyse:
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
            st.markdown('<div class="kaart">', unsafe_allow_html=True)
            st.warning("⚠️ " + resultaat.get(
                "reden_afwijzing",
                "Deze foto werkt helaas niet. Kun jij een nieuwe proberen?"
            ))
            st.markdown('</div>', unsafe_allow_html=True)
            st.stop()

        seizoentype = resultaat.get("seizoentype", "")
        emoji_tabel = {"Lente": "🌸", "Zomer": "☀️", "Herfst": "🍂", "Winter": "❄️"}
        emoji = emoji_tabel.get(seizoentype, "🎨")

        st.markdown(f"""
        <div class="kaart">
            <div class="label">Jouw kleurtype</div>
            <div class="seizoen-badge">{emoji} {seizoentype}</div>
            <p style="color:#444; line-height:1.7; margin:0">{resultaat.get("uitleg", "")}</p>
        </div>
        """, unsafe_allow_html=True)

    # --- Kleurenadvies ---
    st.markdown('<div class="kaart">', unsafe_allow_html=True)
    st.markdown('<div class="label">🎨 Stap 2 — Jouw kleurenadvies</div>', unsafe_allow_html=True)

    col_goed, col_slecht = st.columns(2)

    with col_goed:
        st.markdown("**✅ Kleuren die bij jou passen**")
        chips = " ".join(
            f'<span class="chip-goed">{k}</span>'
            for k in resultaat.get("beste_kleuren", [])
        )
        st.markdown(chips, unsafe_allow_html=True)

    with col_slecht:
        st.markdown("**❌ Beter vermijden**")
        chips = " ".join(
            f'<span class="chip-slecht">{k}</span>'
            for k in resultaat.get("kleuren_vermijden", [])
        )
        st.markdown(chips, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

    # --- Outfit generatie ---
    st.markdown('<div class="kaart">', unsafe_allow_html=True)
    st.markdown('<div class="label">👔 Stap 3 — Outfit-ideeën</div>', unsafe_allow_html=True)
    st.markdown("**Klik hieronder om outfits te genereren op basis van jouw kleuren.**")
    st.caption("Dit duurt zo'n 20–40 seconden per outfit.")

    if st.button("🎨 Genereer mijn outfit-ideeën"):
        beste_drie = resultaat.get("beste_kleuren", [])[:3]
        cols = st.columns(len(beste_drie), gap="medium")

        for i, kleur in enumerate(beste_drie):
            with cols[i]:
                with st.spinner(f"Outfit {i + 1}..."):
                    outfit_bytes = genereer_outfit(seizoentype, kleur)

                if outfit_bytes:
                    outfit_img = Image.open(io.BytesIO(outfit_bytes))
                    st.image(outfit_img, use_container_width=True)
                    st.markdown(f'<div class="outfit-label">{kleur}</div>', unsafe_allow_html=True)
                else:
                    hex_kleur = kleur_naar_hex(kleur)
                    st.markdown(
                        f"<div style='background:{hex_kleur};height:220px;"
                        f"border-radius:12px;display:flex;align-items:center;"
                        f"justify-content:center;color:white;font-size:15px;"
                        f"font-weight:600'>{kleur}</div>",
                        unsafe_allow_html=True
                    )
                    st.markdown(f'<div class="outfit-label">Draag {kleur} tinten</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

else:
    st.markdown("""
    <div style="text-align:center; color:#8A7E72; padding: 40px 0; font-size:0.95rem">
        📤 Upload hierboven een foto om te beginnen
    </div>
    """, unsafe_allow_html=True)
