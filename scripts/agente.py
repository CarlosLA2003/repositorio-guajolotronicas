import ollama
import os
import sys
import re
import yt_dlp
import requests
import urllib.parse
import shutil

# ─────────────────────────────────────────────
#  RUTAS MAESTRAS
# ─────────────────────────────────────────────
DIRECTORIO_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_ASSETS    = os.path.join(DIRECTORIO_SCRIPT, "..", "assets")
CARPETA_GUIONES   = os.path.join(DIRECTORIO_SCRIPT, "..", "guiones")
CARPETA_TEMP      = os.path.join(DIRECTORIO_SCRIPT, "..", "temp")
CARPETA_SFX       = os.path.join(CARPETA_ASSETS, "sfx")
CARPETA_IMAGENES  = os.path.join(CARPETA_ASSETS, "imagenes")
CARPETA_MUSICA    = os.path.join(CARPETA_ASSETS, "musica")
MODELO_IA         = "llama3.2"
FORMATOS_VALIDOS  = ("vertical", "horizontal")

def crear_carpetas():
    for c in [CARPETA_ASSETS, CARPETA_GUIONES, CARPETA_TEMP,
              CARPETA_SFX, CARPETA_IMAGENES, CARPETA_MUSICA]:
        os.makedirs(c, exist_ok=True)

# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def es_archivo_real(nombre, carpeta):
    return os.path.exists(os.path.join(carpeta, nombre))

def limpiar_descripcion(texto):
    texto = re.sub(r'^(BUSCAR|buscar|busqueda):\s*', '', texto, flags=re.IGNORECASE)
    return texto.strip()

# ─────────────────────────────────────────────
#  DESCARGADORES
# ─────────────────────────────────────────────
def descargar_clip(descripcion, indice):
    descripcion = limpiar_descripcion(descripcion)
    nombre      = f"clip_{indice:02d}_{descripcion[:30].replace(' ','_')}.mp4"
    ruta        = os.path.join(CARPETA_ASSETS, nombre)

    if os.path.exists(ruta):
        print(f"  ♻️  Clip ya existe: {nombre}")
        return nombre

    print(f"  🎬 Descargando clip: '{descripcion}'...")
    opts = {
        'format':      'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]',
        'outtmpl':     ruta,
        'quiet':       True,
        'no_warnings': True,
        'noplaylist':  True,
    }
    for query in [f"{descripcion} stock footage", descripcion.split()[0] + " footage"]:
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([f'ytsearch1:{query}'])
            if os.path.exists(ruta):
                print(f"  ✅ Clip descargado: {nombre}")
                return nombre
        except Exception:
            pass

    print(f"  🔄 No se pudo descargar clip, usando fondo.mp4")
    return "fondo.mp4"


def descargar_sfx(descripcion, indice):
    descripcion = limpiar_descripcion(descripcion)
    nombre      = f"sfx_{indice:02d}_{descripcion[:30].replace(' ','_')}.mp3"
    ruta_base   = os.path.join(CARPETA_SFX, nombre.replace('.mp3', ''))
    ruta        = os.path.join(CARPETA_SFX, nombre)

    if os.path.exists(ruta):
        print(f"  ♻️  SFX ya existe: {nombre}")
        return nombre

    print(f"  🔊 Descargando SFX: '{descripcion}'...")
    opts = {
        'format':      'bestaudio/best',
        'outtmpl':     ruta_base + '.%(ext)s',
        'quiet':       True,
        'no_warnings': True,
        'noplaylist':  True,
        'postprocessors': [{'key': 'FFmpegExtractAudio',
                            'preferredcodec': 'mp3',
                            'preferredquality': '192'}],
    }
    for query in [f"{descripcion} sound effect", descripcion.split()[0] + " sound effect"]:
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([f'ytsearch1:{query}'])
            if os.path.exists(ruta):
                print(f"  ✅ SFX descargado: {nombre}")
                return nombre
        except Exception:
            pass

    print(f"  ⚠️  No se pudo descargar SFX: {descripcion}")
    return None


def descargar_musica(descripcion, indice):
    descripcion = limpiar_descripcion(descripcion)
    nombre      = f"musica_{indice:02d}_{descripcion[:30].replace(' ','_')}.mp3"
    ruta_base   = os.path.join(CARPETA_MUSICA, nombre.replace('.mp3', ''))
    ruta        = os.path.join(CARPETA_MUSICA, nombre)

    if os.path.exists(ruta):
        print(f"  ♻️  Música ya existe: {nombre}")
        return nombre

    print(f"  🎵 Descargando música: '{descripcion}'...")
    opts = {
        'format':      'bestaudio/best',
        'outtmpl':     ruta_base + '.%(ext)s',
        'quiet':       True,
        'no_warnings': True,
        'noplaylist':  True,
        'postprocessors': [{'key': 'FFmpegExtractAudio',
                            'preferredcodec': 'mp3',
                            'preferredquality': '192'}],
    }
    for query in [descripcion, "background music instrumental cinematic"]:
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([f'ytsearch1:{query}'])
            if os.path.exists(ruta):
                print(f"  ✅ Música descargada: {nombre}")
                return nombre
        except Exception:
            pass

    print(f"  ⚠️  No se pudo descargar música: {descripcion}")
    return None


def descargar_imagen(descripcion, indice):
    descripcion = limpiar_descripcion(descripcion)
    nombre      = f"img_{indice:02d}_{descripcion[:30].replace(' ','_')}.jpg"
    ruta        = os.path.join(CARPETA_IMAGENES, nombre)

    if os.path.exists(ruta):
        print(f"  ♻️  Imagen ya existe: {nombre}")
        return nombre

    print(f"  🖼️  Descargando imagen: '{descripcion}'...")
    for query in [descripcion, ' '.join(descripcion.split()[:2])]:
        try:
            q   = urllib.parse.quote(query)
            url = f"https://source.unsplash.com/1280x720/?{q}"
            r   = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
            if r.status_code == 200 and len(r.content) > 5000:
                with open(ruta, 'wb') as f:
                    f.write(r.content)
                print(f"  ✅ Imagen descargada: {nombre}")
                return nombre
        except Exception:
            pass

    print(f"  ⚠️  No se pudo descargar imagen: {descripcion}")
    return None

# ─────────────────────────────────────────────
#  GENERADOR DE GUIÓN
# ─────────────────────────────────────────────
def generar_guion(tema, instrucciones_extra=""):
    print(f"\n🧠 Pensando el guión sobre: '{tema}'...")

    extra = f"\nINSTRUCCIONES ESPECIALES: {instrucciones_extra}" if instrucciones_extra else ""

    prompt = f"""Eres un director creativo experto en videos virales en español.

Escribe un guion COMPLETO para un video corto (60-90 seg) sobre: "{tema}"
{extra}

USA EXACTAMENTE ESTOS FORMATOS de comandos:

  {{pausa: 2s}}
  {{sfx: descripcion breve en ingles}}
  {{clip: descripcion breve en ingles, 0:00-0:08}}
  {{imagen: descripcion breve en ingles, 3s}}
  {{musica: descripcion breve en ingles}}

EJEMPLOS CORRECTOS:
  {{clip: entrepreneur working at desk, 0:00-0:08}}
  {{sfx: crowd applause}}
  {{imagen: road to success motivation, 3s}}
  {{musica: epic motivational background}}

REGLAS:
- Escribe SOLO el guion, SIN etiquetas Narrador: Voz: [Intro] ni comentarios al final
- Sin tildes (escribe "exito" no "éxito", "que" no "qué")
- Maximo 8 segundos por clip: siempre 0:00-0:08
- Termina SIEMPRE con {{musica: descripcion en ingles}}
- Incluye entre 3 y 5 clips o imagenes

Guion:"""

    respuesta = ollama.chat(model=MODELO_IA,
                            messages=[{"role": "user", "content": prompt}])
    guion = respuesta['message']['content'].strip()

    # Limpieza defensiva
    guion = re.sub(r'\*\*[^*]+\*\*\n?', '', guion)
    guion = re.sub(r'\*[^*]+\*\n?', '', guion)
    guion = re.sub(r'^\[.*?\]\s*$', '', guion, flags=re.MULTILINE)
    guion = re.sub(r'^(Narrador|Voz|Locutor|Host|Presentador):\s*"?', '', guion, flags=re.MULTILINE)
    guion = re.sub(r'^(Pausa dramatica|Pausa|Dramatic pause)[^\n{]*$', '', guion, flags=re.MULTILINE|re.IGNORECASE)
    guion = re.sub(r'"$', '', guion, flags=re.MULTILINE)
    guion = re.sub(r'^\d+:\d+\s*[-–]\s*\d+:\d+\s*$', '', guion, flags=re.MULTILINE)
    guion = re.sub(r'(Nota|Note):.*', '', guion, flags=re.DOTALL|re.IGNORECASE)
    guion = re.sub(r'\n{3,}', '\n\n', guion).strip()

    print("✅ Guion generado.")
    return guion

# ─────────────────────────────────────────────
#  RESOLVER RECURSOS — catch-all definitivo
# ─────────────────────────────────────────────
def resolver_recursos(guion):
    cont = {'clip': 0, 'sfx': 0, 'img': 0, 'musica': 0}

    # ── CLIPS ──────────────────────────────────────────────────────
    for m in re.finditer(r'\{clip:\s*([^,]+),\s*(\d+:\d+)\s*-\s*(\d+:\d+)\s*\}', guion):
        descripcion = m.group(1).strip()
        t_inicio    = m.group(2)
        t_fin       = m.group(3)
        cont['clip'] += 1

        if descripcion.endswith('.mp4') and es_archivo_real(descripcion, CARPETA_ASSETS):
            continue

        nombre = descargar_clip(descripcion, cont['clip'])
        guion  = guion.replace(m.group(0), f'{{clip: {nombre}, {t_inicio}-{t_fin}}}')

    # ── SFX ────────────────────────────────────────────────────────
    for m in re.finditer(r'\{sfx:\s*([^}]+)\}', guion):
        descripcion = m.group(1).strip()
        cont['sfx'] += 1

        if (es_archivo_real(descripcion, CARPETA_SFX) or
                es_archivo_real(descripcion + '.mp3', CARPETA_SFX)):
            continue

        desc_limpia = re.sub(r',?\s*\d+s?\s*-\s*\d+s?\s*$', '', descripcion).strip()
        nombre = descargar_sfx(desc_limpia, cont['sfx'])
        if nombre:
            guion = guion.replace(m.group(0), f'{{sfx: {nombre}}}')
        else:
            guion = guion.replace(m.group(0), '')

    # ── IMÁGENES ───────────────────────────────────────────────────
    for m in re.finditer(r'\{imagen:\s*([^,}]+),\s*([^}]+)\}', guion):
        descripcion  = m.group(1).strip()
        duracion_raw = m.group(2).strip()
        cont['img'] += 1

        dur_num = re.sub(r'[^\d.]', '', duracion_raw)
        try:
            dur_num = str(int(float(dur_num))) if dur_num else "3"
        except Exception:
            dur_num = "3"
        duracion = dur_num + "s"

        if es_archivo_real(descripcion, CARPETA_IMAGENES):
            continue

        nombre = descargar_imagen(descripcion, cont['img'])
        if nombre:
            guion = guion.replace(m.group(0), f'{{imagen: {nombre}, {duracion}}}')
        else:
            guion = guion.replace(m.group(0), '')

    # ── MÚSICA ─────────────────────────────────────────────────────
    for m in re.finditer(r'\{musica:\s*([^}]+)\}', guion):
        descripcion = m.group(1).strip()
        cont['musica'] += 1

        if (es_archivo_real(descripcion, CARPETA_MUSICA) or
                es_archivo_real(descripcion + '.mp3', CARPETA_MUSICA)):
            continue

        nombre = descargar_musica(descripcion, cont['musica'])
        if nombre:
            guion = guion.replace(m.group(0), f'{{musica: {nombre}}}')
        else:
            guion = guion.replace(m.group(0), '')

    return guion

# ─────────────────────────────────────────────
#  GUARDAR GUIÓN
# ─────────────────────────────────────────────
def guardar_guion(guion, nombre_base):
    ruta = os.path.join(CARPETA_GUIONES, f"{nombre_base}.txt")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(guion)
    print(f"\n💾 Guion guardado: guiones/{nombre_base}.txt")

# ─────────────────────────────────────────────
#  AGENTE PRINCIPAL
# ─────────────────────────────────────────────
def correr_agente(tema, nombre_base, instrucciones_extra="", formato="vertical"):
    crear_carpetas()

    # Validar formato antes de empezar
    if formato not in FORMATOS_VALIDOS:
        print(f"❌ Formato '{formato}' no válido. Usa: {', '.join(FORMATOS_VALIDOS)}")
        sys.exit(1)

    print(f"\n{'='*55}")
    print(f"  🤖 AGENTE GUAJOLOTRONICA")
    print(f"  Tema     : {tema}")
    print(f"  Episodio : {nombre_base}")
    print(f"  Formato  : {formato}")
    if instrucciones_extra:
        print(f"  Extra    : {instrucciones_extra}")
    print(f"{'='*55}")

    guion = generar_guion(tema, instrucciones_extra)
    print(f"\n{'─'*55}\n📄 GUION GENERADO:\n{'─'*55}")
    print(guion)
    print('─'*55)

    print(f"\n📥 Resolviendo y descargando recursos...")
    guion_resuelto = resolver_recursos(guion)

    print(f"\n{'─'*55}\n📄 GUION FINAL:\n{'─'*55}")
    print(guion_resuelto)
    print('─'*55)

    guardar_guion(guion_resuelto, nombre_base)

    print(f"\n🏭 Lanzando Ensamblador Maestro [{formato}]...\n")
    from ensamblador import ensamblar
    ensamblar(nombre_base, formato)   # ★ pasa el formato al ensamblador

# ─────────────────────────────────────────────
#  EJECUCIÓN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("❌ Faltan argumentos.")
        print()
        print('💡 Uso basico  : python agente.py "tema" episodio')
        print('💡 Con extras  : python agente.py "tema" episodio "instrucciones"')
        print('💡 Con formato : python agente.py "tema" episodio "instrucciones" formato')
        print()
        print('   Formatos: vertical (default), horizontal')
        print()
        print('Ejemplos:')
        print('  python agente.py "curiosidades del espacio" ep03')
        print('  python agente.py "errores de emprendedores" ep04 "tono motivacional"')
        print('  python agente.py "errores de emprendedores" ep04 "tono motivacional" vertical')
        print('  python agente.py "tips de productividad" ep05 "estilo youtube" horizontal')
        sys.exit(1)

    tema            = sys.argv[1]
    nombre_episodio = sys.argv[2]
    extras          = sys.argv[3] if len(sys.argv) > 3 else ""
    formato         = sys.argv[4] if len(sys.argv) > 4 else "vertical"

    correr_agente(tema, nombre_episodio, extras, formato)