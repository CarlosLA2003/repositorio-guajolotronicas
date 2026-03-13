import os
import sys
from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips

# ─────────────────────────────────────────────
#  FORMATOS DISPONIBLES
# ─────────────────────────────────────────────
FORMATOS = {
    "vertical":   {"ancho": 1080, "alto": 1920, "label": "TikTok / Reels / Shorts (9:16)"},
    "horizontal": {"ancho": 1920, "alto": 1080, "label": "YouTube / Estándar (16:9)"},
}

# ─────────────────────────────────────────────
#  RECORTE CENTRAL — sin franjas, para cualquier formato
# ─────────────────────────────────────────────
def centrar_y_recortar(clip, ancho_final, alto_final):
    """
    Escala el clip para cubrir exactamente el lienzo destino
    y lo recorta desde el centro. Cero franjas negras.
    Funciona tanto para 1080x1920 como para 1920x1080.
    """
    escala_ancho  = ancho_final / clip.w
    escala_alto   = alto_final  / clip.h
    escala        = max(escala_ancho, escala_alto)   # max → siempre cubre, nunca deja franjas

    clip_escalado = clip.resized(escala)

    clip_recortado = clip_escalado.cropped(
        x_center = clip_escalado.w / 2,
        y_center = clip_escalado.h / 2,
        width    = ancho_final,
        height   = alto_final,
    )

    return clip_recortado

# ─────────────────────────────────────────────
#  ENSAMBLADOR PRINCIPAL
# ─────────────────────────────────────────────
def ensamblar_video(nombre_base, formato="vertical"):

    # ── Validar formato ────────────────────────
    if formato not in FORMATOS:
        print(f"❌ Formato '{formato}' no válido.")
        print(f"   Formatos disponibles: {', '.join(FORMATOS.keys())}")
        print(f"   Ejemplo: python generador_video.py ep01 vertical")
        sys.exit(1)

    cfg         = FORMATOS[formato]
    ancho_final = cfg["ancho"]
    alto_final  = cfg["alto"]

    # ── Rutas ──────────────────────────────────
    directorio_script = os.path.dirname(os.path.abspath(__file__))
    carpeta_assets    = os.path.join(directorio_script, "..", "assets")
    carpeta_outputs   = os.path.join(directorio_script, "..", "outputs")
    os.makedirs(carpeta_outputs, exist_ok=True)

    ruta_audio       = os.path.join(carpeta_assets, f"{nombre_base}.mp3")
    ruta_video_fondo = os.path.join(carpeta_assets, "fondo.mp4")
    ruta_salida      = os.path.join(carpeta_outputs, f"{nombre_base}_final.mp4")

    # ── Verificación ───────────────────────────
    if not os.path.exists(ruta_audio):
        print(f"❌ No se encontró el audio: {nombre_base}.mp3 en assets/")
        sys.exit(1)
    if not os.path.exists(ruta_video_fondo):
        print("❌ No se encontró fondo.mp4 en assets/")
        sys.exit(1)

    print(f"\n🎬 Ensamblando: {nombre_base}")
    print(f"   Formato : {cfg['label']}")
    print(f"   Lienzo  : {ancho_final}x{alto_final}\n")

    # ── Audio ──────────────────────────────────
    audio          = AudioFileClip(ruta_audio)
    duracion_total = audio.duration
    print(f"→ Duración del audio: {duracion_total:.2f}s")

    # ── Video de fondo ─────────────────────────
    print("→ Procesando video de fondo...")
    fondo_raw = VideoFileClip(ruta_video_fondo)

    # Repetir si el fondo es más corto que el audio
    if fondo_raw.duration < duracion_total:
        veces     = int(duracion_total / fondo_raw.duration) + 1
        fondo_raw = concatenate_videoclips([fondo_raw] * veces)

    fondo_procesado = centrar_y_recortar(fondo_raw, ancho_final, alto_final)
    fondo_final     = fondo_procesado.subclipped(0, duracion_total)

    # ── Unir audio y video ─────────────────────
    video_final = fondo_final.with_audio(audio)

    # ── Verificación de resolución ──────────────
    print(f"→ Resolución confirmada: {video_final.w}x{video_final.h}")
    if video_final.w != ancho_final or video_final.h != alto_final:
        print(f"❌ Error de resolución inesperado: {video_final.w}x{video_final.h}")
        sys.exit(1)

    # ── Renderizar ─────────────────────────────
    print("⏳ Renderizando video... un momento.\n")
    video_final.write_videofile(
        ruta_salida,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        threads=4,
        preset="fast",
        logger=None,
    )

    print(f"\n✅ ¡Listo! Guardado como: {nombre_base}_final.mp4")
    print(f"   Resolución : {ancho_final}x{alto_final}")
    print(f"   Duración   : {duracion_total:.2f}s")
    print(f"   Formato    : {cfg['label']}\n")

    # ── Limpieza de memoria ─────────────────────
    audio.close()
    fondo_raw.close()
    video_final.close()

# ─────────────────────────────────────────────
#  EJECUCIÓN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ Faltó el nombre del archivo base.")
        print()
        print("💡 Uso:")
        print("   python generador_video.py <nombre_base>")
        print("   python generador_video.py <nombre_base> <formato>")
        print()
        print("   Formatos: vertical (default), horizontal")
        print()
        print("Ejemplos:")
        print("   python generador_video.py ep01_prueba")
        print("   python generador_video.py ep01_prueba vertical")
        print("   python generador_video.py ep01_prueba horizontal")
        sys.exit(1)

    nombre_base = sys.argv[1]
    formato     = sys.argv[2] if len(sys.argv) > 2 else "vertical"

    ensamblar_video(nombre_base, formato)