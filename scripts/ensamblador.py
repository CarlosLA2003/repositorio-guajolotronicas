import os
import sys
import asyncio
import edge_tts
import yt_dlp
from moviepy import vfx
from moviepy import (
    VideoFileClip, AudioFileClip, ImageClip,
    CompositeVideoClip, CompositeAudioClip,
    concatenate_videoclips, AudioClip
)
from parser_guion import parsear_guion
import numpy as np

# ─────────────────────────────────────────────
#  FORMATOS DISPONIBLES
# ─────────────────────────────────────────────
FORMATOS = {
    "vertical":   {"ancho": 1080, "alto": 1920, "label": "TikTok / Reels / Shorts (9:16)"},
    "horizontal": {"ancho": 1920, "alto": 1080, "label": "YouTube / Estándar (16:9)"},
}

# ─────────────────────────────────────────────
#  RUTAS MAESTRAS
# ─────────────────────────────────────────────
DIRECTORIO_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CARPETA_ASSETS    = os.path.join(DIRECTORIO_SCRIPT, "..", "assets")
CARPETA_OUTPUTS   = os.path.join(DIRECTORIO_SCRIPT, "..", "outputs")
CARPETA_SFX       = os.path.join(CARPETA_ASSETS, "sfx")
CARPETA_MUSICA    = os.path.join(CARPETA_ASSETS, "musica")
CARPETA_IMAGENES  = os.path.join(CARPETA_ASSETS, "imagenes")
CARPETA_TEMP      = os.path.join(DIRECTORIO_SCRIPT, "..", "temp")

def crear_carpetas():
    for carpeta in [CARPETA_ASSETS, CARPETA_OUTPUTS, CARPETA_SFX,
                    CARPETA_MUSICA, CARPETA_IMAGENES, CARPETA_TEMP]:
        os.makedirs(carpeta, exist_ok=True)

# ─────────────────────────────────────────────
#  RECORTE CENTRAL — sin franjas, para cualquier clip
# ─────────────────────────────────────────────
def centrar_y_recortar(clip, ancho_final, alto_final):
    """
    Escala el clip para cubrir el lienzo destino sin franjas negras,
    luego recorta desde el centro exacto.
    Funciona con cualquier resolución de origen.
    """
    escala_ancho  = ancho_final / clip.w
    escala_alto   = alto_final  / clip.h
    escala        = max(escala_ancho, escala_alto)  # max → siempre cubre

    clip_escalado = clip.resized(escala)

    clip_recortado = clip_escalado.cropped(
        x_center = clip_escalado.w / 2,
        y_center = clip_escalado.h / 2,
        width    = ancho_final,
        height   = alto_final,
    )
    return clip_recortado

def quitar_franjas_negras(clip):
    """Analiza un frame del clip para detectar y recortar franjas negras incrustadas."""
    try:
        # Tomamos una muestra a la mitad del clip
        frame = clip.get_frame(clip.duration / 2)
        
        # Sumamos los colores. Si es menor a 30, es prácticamente negro oscuro
        es_no_negro = np.sum(frame, axis=2) > 30
        
        # Encontramos los límites donde empieza a haber imagen real
        filas_validas = np.any(es_no_negro, axis=1)
        cols_validas = np.any(es_no_negro, axis=0)
        
        if not np.any(filas_validas) or not np.any(cols_validas):
            return clip # Si algo falla y todo se ve negro, no tocamos nada
            
        y_min, y_max = np.where(filas_validas)[0][[0, -1]]
        x_min, x_max = np.where(cols_validas)[0][[0, -1]]
        
        # Margen de seguridad para no cortar píxeles útiles
        margen = 4
        y_min = max(0, y_min - margen)
        y_max = min(clip.h, y_max + margen)
        x_min = max(0, x_min - margen)
        x_max = min(clip.w, x_max + margen)
        
        # Si la imagen ya estaba limpia (sin franjas), la devolvemos intacta
        if (y_max - y_min >= clip.h - 10) and (x_max - x_min >= clip.w - 10):
            return clip
            
        print(f"  ✂️  Limpiando franjas negras: de {clip.w}x{clip.h} a {x_max-x_min}x{y_max-y_min}")
        return clip.cropped(x1=x_min, y1=y_min, x2=x_max, y2=y_max)
        
    except Exception as e:
        print(f"  ⚠️  No se pudieron quitar franjas: {e}")
        return clip

# ─────────────────────────────────────────────
#  VOZ
# ─────────────────────────────────────────────
async def generar_voz_fragmento(texto, ruta_salida, voz="es-MX-JorgeNeural"):
    comunicador = edge_tts.Communicate(texto, voz, rate="+15%", pitch="+10Hz")
    await comunicador.save(ruta_salida)

# ─────────────────────────────────────────────
#  YOUTUBE
# ─────────────────────────────────────────────
def descargar_youtube(url, ruta_salida):
    print(f"  ⬇️  Descargando de YouTube...")
    opciones = {
        'format':  'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]',
        'outtmpl': ruta_salida,
        'quiet':   True,
    }
    with yt_dlp.YoutubeDL(opciones) as ydl:
        ydl.download([url])
    print(f"  ✅ Descarga completa.")

# ─────────────────────────────────────────────
#  EFECTOS VISUALES
# ─────────────────────────────────────────────
def aplicar_zoom(clip, factor=1.06):
    """Zoom lento progresivo tipo Ken Burns."""
    def zoom_frame(get_frame, t):
        frame    = get_frame(t)
        progreso = t / clip.duration if clip.duration > 0 else 0
        escala   = 1.0 + (factor - 1.0) * progreso
        h, w     = frame.shape[:2]
        nuevo_h  = int(h / escala)
        nuevo_w  = int(w / escala)
        y1       = (h - nuevo_h) // 2
        x1       = (w - nuevo_w) // 2
        recorte  = frame[y1:y1+nuevo_h, x1:x1+nuevo_w]
        import cv2
        return cv2.resize(recorte, (w, h), interpolation=cv2.INTER_LINEAR)
    return clip.transform(zoom_frame)

def aplicar_fadein(clip, duracion=0.3):
    return clip.with_effects([vfx.FadeIn(duracion)])

def aplicar_fadeout(clip, duracion=0.3):
    return clip.with_effects([vfx.FadeOut(duracion)])

# ─────────────────────────────────────────────
#  SEGMENTOS
# ─────────────────────────────────────────────
def construir_segmento_voz(texto, indice, ancho_final, alto_final):
    ruta_audio_temp  = os.path.join(CARPETA_TEMP, f"voz_{indice}.mp3")
    ruta_video_fondo = os.path.join(CARPETA_ASSETS, "fondo.mp4")

    print(f"  🎙️  Generando voz: '{texto[:55]}...'" if len(texto) > 55 else f"  🎙️  Generando voz: '{texto}'")
    asyncio.run(generar_voz_fragmento(texto, ruta_audio_temp))

    audio     = AudioFileClip(ruta_audio_temp)
    fondo_raw = VideoFileClip(ruta_video_fondo)

    # Repetir fondo si es más corto que el fragmento de voz
    if fondo_raw.duration < audio.duration:
        veces     = int(audio.duration / fondo_raw.duration) + 1
        fondo_raw = concatenate_videoclips([fondo_raw] * veces)

    # ★ Aplicar center-crop al fondo también
    fondo_crop    = centrar_y_recortar(fondo_raw, ancho_final, alto_final)
    fondo_cortado = fondo_crop.subclipped(0, audio.duration)
    return fondo_cortado.with_audio(audio)


def construir_segmento_clip(instruccion, indice, ancho_final, alto_final):
    fuente     = instruccion['fuente']
    inicio     = instruccion['inicio']
    fin        = instruccion['fin']
    es_youtube = instruccion['es_youtube']

    if es_youtube:
        ruta_descarga = os.path.join(CARPETA_TEMP, f"yt_{indice}.mp4")
        descargar_youtube(fuente, ruta_descarga)
        ruta_video = ruta_descarga
    else:
        ruta_video = os.path.join(CARPETA_ASSETS, fuente)

    if not os.path.exists(ruta_video):
        print(f"  ❌ No se encontró el video: {ruta_video}")
        return None

    print(f"  ✂️  Recortando clip: {fuente} [{inicio}s → {fin}s]")
    video_cargado = VideoFileClip(ruta_video)

    fin_real = min(fin, video_cargado.duration)
    if fin_real < fin:
        print(f"  ⚠️  Clip dura {video_cargado.duration:.1f}s, ajustando a {fin_real:.1f}s")

    clip = video_cargado.subclipped(inicio, fin_real)

    # ★ 1. Primero quitamos franjas negras falsas del archivo original
    clip = quitar_franjas_negras(clip)

    # ★ 2. Luego hacemos el center-crop para forzarlo a nuestra pantalla
    clip = centrar_y_recortar(clip, ancho_final, alto_final)

    # Efectos visuales encima del clip ya recortado
    try:
        clip = aplicar_zoom(clip, factor=1.06)
        clip = aplicar_fadein(clip, 0.3)
        clip = aplicar_fadeout(clip, 0.3)
        print(f"  ✨ Zoom + fade aplicados")
    except Exception as e:
        print(f"  ⚠️  Efectos no aplicados: {e}")

    return clip


def construir_segmento_imagen(instruccion, indice, ancho_final, alto_final):
    archivo  = instruccion['archivo']
    duracion = instruccion['duracion']
    ruta_img = os.path.join(CARPETA_IMAGENES, archivo)

    if not os.path.exists(ruta_img):
        print(f"  ❌ No se encontró la imagen: {archivo}")
        return None

    print(f"  🖼️  Imagen: {archivo} ({duracion}s)")

    clip = ImageClip(ruta_img, duration=duracion)

    # ★ Center-crop para que la imagen llene la pantalla completa
    clip = centrar_y_recortar(clip, ancho_final, alto_final)

    try:
        clip = aplicar_zoom(clip, factor=1.08)
        clip = aplicar_fadein(clip, 0.4)
        clip = aplicar_fadeout(clip, 0.4)
        print(f"  ✨ Zoom aplicado a imagen")
    except Exception as e:
        print(f"  ⚠️  Efectos en imagen no aplicados: {e}")

    return clip


def construir_segmento_pausa(duracion, ancho_final, alto_final):
    ruta_video_fondo = os.path.join(CARPETA_ASSETS, "fondo.mp4")
    print(f"  ⏸️  Pausa de {duracion}s")
    fondo_raw = VideoFileClip(ruta_video_fondo)
    fondo_crop = centrar_y_recortar(fondo_raw, ancho_final, alto_final)
    video      = fondo_crop.subclipped(0, duracion)
    silencio   = AudioClip(
        lambda t: np.zeros((len(np.atleast_1d(t)), 2)) if np.ndim(t) > 0 else np.zeros(2),
        duration=duracion, fps=44100
    )
    return video.with_audio(silencio)


def aplicar_musica_de_fondo(video_final, nombre_musica, volumen=0.15):
    ruta_musica = os.path.join(CARPETA_MUSICA, nombre_musica)
    if not os.path.exists(ruta_musica):
        print(f"  ⚠️  Música no encontrada: {nombre_musica}")
        return video_final

    print(f"  🎵 Mezclando música: {nombre_musica}")
    musica = AudioFileClip(ruta_musica)
    musica = musica.with_volume_scaled(volumen)

    if musica.duration < video_final.duration:
        from moviepy import concatenate_audioclips
        veces  = int(video_final.duration / musica.duration) + 1
        musica = concatenate_audioclips([musica] * veces)

    musica         = musica.subclipped(0, video_final.duration)
    audio_mezclado = CompositeAudioClip([video_final.audio, musica])
    return video_final.with_audio(audio_mezclado)


def aplicar_sfx(nombre_sfx):
    nombre_limpio = nombre_sfx.strip()
    if not nombre_limpio.endswith('.mp3'):
        nombre_limpio += '.mp3'

    ruta_sfx = os.path.join(CARPETA_SFX, nombre_limpio)
    if not os.path.exists(ruta_sfx):
        print(f"  ⚠️  SFX no encontrado: {nombre_limpio}")
        return None

    print(f"  🔊 SFX: {nombre_limpio}")
    return AudioFileClip(ruta_sfx)

# ─────────────────────────────────────────────
#  ENSAMBLADOR PRINCIPAL
# ─────────────────────────────────────────────
def ensamblar(nombre_base, formato="vertical"):

    # ── Validar formato ────────────────────────
    if formato not in FORMATOS:
        print(f"❌ Formato '{formato}' no válido. Usa: {', '.join(FORMATOS.keys())}")
        sys.exit(1)

    cfg         = FORMATOS[formato]
    ancho_final = cfg["ancho"]
    alto_final  = cfg["alto"]

    crear_carpetas()

    print(f"\n{'='*50}")
    print(f"  🏭 ENSAMBLADOR MAESTRO — {nombre_base}")
    print(f"  Formato : {cfg['label']}")
    print(f"  Lienzo  : {ancho_final}x{alto_final}")
    print(f"{'='*50}\n")

    instrucciones = parsear_guion(nombre_base)
    if not instrucciones:
        print("❌ No se encontraron instrucciones.")
        return

    print(f"📋 {len(instrucciones)} instrucciones detectadas.\n")

    segmentos_video  = []
    musica_pendiente = None
    sfx_pendientes   = []
    tiempo_actual    = 0.0

    for i, instruccion in enumerate(instrucciones):
        tipo = instruccion['tipo']
        print(f"[{i+1}/{len(instrucciones)}] Procesando: {tipo.upper()}")

        if tipo == 'voz':
            seg = construir_segmento_voz(instruccion['texto'], i, ancho_final, alto_final)
            if seg:
                segmentos_video.append(seg)
                tiempo_actual += seg.duration

        elif tipo == 'clip':
            seg = construir_segmento_clip(instruccion, i, ancho_final, alto_final)
            if seg:
                segmentos_video.append(seg)
                tiempo_actual += seg.duration

        elif tipo == 'imagen':
            seg = construir_segmento_imagen(instruccion, i, ancho_final, alto_final)
            if seg:
                segmentos_video.append(seg)
                tiempo_actual += instruccion['duracion']

        elif tipo == 'pausa':
            seg = construir_segmento_pausa(instruccion['duracion'], ancho_final, alto_final)
            if seg:
                segmentos_video.append(seg)
                tiempo_actual += instruccion['duracion']

        elif tipo == 'sfx':
            sfx_clip = aplicar_sfx(instruccion['nombre'])
            if sfx_clip:
                sfx_pendientes.append((sfx_clip, tiempo_actual))

        elif tipo == 'musica':
            musica_pendiente = instruccion['nombre']

        print()

    if not segmentos_video:
        print("❌ No se generó ningún segmento.")
        return

    print("🔗 Concatenando segmentos...")
    video_completo = concatenate_videoclips(segmentos_video, method="compose")

    if sfx_pendientes:
        print(f"🔊 Aplicando {len(sfx_pendientes)} efectos de sonido...")
        audio_capas = [video_completo.audio]
        for sfx_clip, t_inicio in sfx_pendientes:
            audio_capas.append(sfx_clip.with_start(t_inicio))
        video_completo = video_completo.with_audio(CompositeAudioClip(audio_capas))

    if musica_pendiente:
        video_completo = aplicar_musica_de_fondo(video_completo, musica_pendiente)

    ruta_salida = os.path.join(CARPETA_OUTPUTS, f"{nombre_base}_final.mp4")
    print(f"\n⏳ Renderizando {ancho_final}x{alto_final}... paciencia.\n")
    video_completo.write_videofile(
        ruta_salida, fps=30, codec="h264_nvenc",
        audio_codec="aac", threads=4, preset="fast", logger=None
    )

    print(f"\n{'='*50}")
    print(f"  ✅ ¡LISTO! {nombre_base}_final.mp4")
    print(f"  Resolución: {ancho_final}x{alto_final} | {cfg['label']}")
    print(f"{'='*50}\n")

    for seg in segmentos_video:
        try: seg.close()
        except Exception: pass
    video_completo.close()

# ─────────────────────────────────────────────
#  EJECUCIÓN DIRECTA
# ─────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("💡 Uso:     python ensamblador.py <episodio> [formato]")
        print("   Ejemplo: python ensamblador.py ep07 vertical")
        print("   Ejemplo: python ensamblador.py ep07 horizontal")
        print("   (formato por defecto: vertical)")
        sys.exit(1)

    nombre  = sys.argv[1]
    formato = sys.argv[2] if len(sys.argv) > 2 else "vertical"
    ensamblar(nombre, formato)