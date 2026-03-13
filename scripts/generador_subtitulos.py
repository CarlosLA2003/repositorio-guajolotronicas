import whisper
import os
import sys
from moviepy import VideoFileClip, TextClip, CompositeVideoClip

def quitar_tildes(texto):
    reemplazos = {
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
        'Á': 'A', 'É': 'E', 'Í': 'I', 'Ó': 'O', 'Ú': 'U',
        'ü': 'u', 'Ü': 'U', 'ñ': 'n', 'Ñ': 'N'
    }
    for con_tilde, sin_tilde in reemplazos.items():
        texto = texto.replace(con_tilde, sin_tilde)
    return texto

def agrupar_en_bloques(palabras, palabras_por_bloque=3):
    """Agrupa las palabras en bloques de N palabras, respetando los tiempos."""
    bloques = []
    for i in range(0, len(palabras), palabras_por_bloque):
        grupo = palabras[i:i + palabras_por_bloque]
        texto_unido = ' '.join([p['texto'] for p in grupo])
        bloques.append({
            'texto': texto_unido,
            'inicio': grupo[0]['inicio'],
            'fin':    grupo[-1]['fin']
        })
    return bloques

def transcribir_por_palabras(ruta_audio):
    print("🤖 Cargando modelo de IA Whisper...")
    modelo = whisper.load_model("base")
    print("👂 Transcribiendo audio...")
    resultado = modelo.transcribe(ruta_audio, language="es", word_timestamps=True)

    palabras = []
    for segmento in resultado['segments']:
        for palabra_data in segmento.get('words', []):
            palabras.append({
                'texto': palabra_data['word'].strip(),
                'inicio': palabra_data['start'],
                'fin':    palabra_data['end']
            })

    print(f"✅ {len(palabras)} palabras detectadas.")
    return palabras

def crear_video_con_subtitulos(nombre_base):
    # 1. Rutas
    directorio_script  = os.path.dirname(os.path.abspath(__file__))
    carpeta_outputs    = os.path.join(directorio_script, "..", "outputs")
    carpeta_assets     = os.path.join(directorio_script, "..", "assets")
    ruta_video_entrada = os.path.join(carpeta_outputs, f"{nombre_base}_final.mp4")
    ruta_audio         = os.path.join(carpeta_assets,  f"{nombre_base}.mp3")
    ruta_video_salida  = os.path.join(carpeta_outputs, f"{nombre_base}_subtitulado.mp4")

    # 2. Verificación
    if not os.path.exists(ruta_video_entrada):
        print(f"❌ No encuentro '{nombre_base}_final.mp4' en outputs.")
        return
    if not os.path.exists(ruta_audio):
        print(f"❌ No encuentro '{nombre_base}.mp3' en assets.")
        return

    # 3. Transcribir y agrupar
    palabras = transcribir_por_palabras(ruta_audio)
    bloques  = agrupar_en_bloques(palabras, palabras_por_bloque=3)
    print(f"📦 {len(bloques)} bloques de subtítulos creados.")

    # 4. Cargar video y calcular posición en PÍXELES FIJOS
    print("🎬 Cargando video...")
    video = VideoFileClip(ruta_video_entrada)

    ancho_sub  = int(video.w * 0.88)
    # Posición fija: a 85% del alto total, en píxeles exactos
    pos_y_fija = int(video.h * 0.80)

    # 5. Crear clips por bloque
    clips_texto = []
    for bloque in bloques:
        texto_limpio = quitar_tildes(bloque['texto'].upper())
        if not texto_limpio.strip():
            continue

        clip = (
            TextClip(
                text=texto_limpio,
                font_size=85,
                color='yellow',
                stroke_color='black',
                stroke_width=5,
                method='caption',
                size=(ancho_sub, None),
                text_align='center',
            )
            .with_position(('center', pos_y_fija))   # ← Píxeles fijos, no porcentaje
            .with_start(bloque['inicio'])
            .with_end(bloque['fin'])
        )
        clips_texto.append(clip)

    # 6. Ensamblar y renderizar
    print("⚙️  Ensamblando clips...")
    video_final = CompositeVideoClip([video] + clips_texto)

    print("⏳ Renderizando... paciencia.")
    video_final.write_videofile(
        ruta_video_salida,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        logger=None
    )

    print(f"✅ ¡Listo! Guardado como: {nombre_base}_subtitulado.mp4")
    video.close()
    video_final.close()

# === EJECUCIÓN ===
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ Faltó el nombre del archivo.")
        print("💡 Ejemplo: python generador_subtitulos.py ep01_prueba")
    else:
        crear_video_con_subtitulos(sys.argv[1])