import edge_tts
import asyncio
import os
import sys
import re

async def crear_audio_desde_archivo(nombre_archivo_texto):
    voz = "es-MX-JorgeNeural"

    directorio_script = os.path.dirname(os.path.abspath(__file__))
    carpeta_guiones   = os.path.join(directorio_script, "..", "guiones")
    carpeta_assets    = os.path.join(directorio_script, "..", "assets")

    if not os.path.exists(carpeta_assets):
        os.makedirs(carpeta_assets)

    ruta_txt       = os.path.join(carpeta_guiones, f"{nombre_archivo_texto}.txt")
    ruta_salida_mp3 = os.path.join(carpeta_assets, f"{nombre_archivo_texto}.mp3")

    try:
        with open(ruta_txt, "r", encoding="utf-8") as archivo:
            texto_crudo = archivo.read()
    except FileNotFoundError:
        print(f"❌ Error: No se encontró '{nombre_archivo_texto}.txt' en guiones.")
        return

    # ── NUEVO: eliminar todos los comandos {comando} antes de narrar ──
    texto_limpio = re.sub(r'\{[^}]*\}', '', texto_crudo)   # borra {cualquier cosa}
    texto_limpio = texto_limpio.replace('\n', ' ').strip()  # une líneas

    print(f"📄 Guion leído. Comandos ignorados para la voz.")
    print(f"🎙️  Generando audio en: {ruta_salida_mp3}...")

    try:
        comunicador = edge_tts.Communicate(texto_limpio, voz, rate="+15%", pitch="+10Hz")
        await comunicador.save(ruta_salida_mp3)
        print(f"✅ ¡Audio guardado como {nombre_archivo_texto}.mp3!")
    except Exception as e:
        print(f"❌ Error de red o servidor: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ Faltó el nombre del guion.")
        print("💡 Ejemplo: python generador_voz.py ep02")
    else:
        asyncio.run(crear_audio_desde_archivo(sys.argv[1]))