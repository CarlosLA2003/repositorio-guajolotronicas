import re
import os

def parsear_guion(nombre_base):
    directorio_script = os.path.dirname(os.path.abspath(__file__))
    carpeta_guiones   = os.path.join(directorio_script, "..", "guiones")
    ruta_txt          = os.path.join(carpeta_guiones, f"{nombre_base}.txt")

    try:
        with open(ruta_txt, "r", encoding="utf-8") as f:
            lineas = f.readlines()
    except FileNotFoundError:
        print(f"❌ No se encontró '{nombre_base}.txt' en guiones.")
        return []

    instrucciones    = []
    texto_acumulado  = []

    for linea in lineas:
        linea = linea.strip()
        if not linea:
            continue

        match = re.fullmatch(r'\{(.+?)\}', linea)

        if match:
            # Guardar texto acumulado antes del comando
            if texto_acumulado:
                instrucciones.append({
                    'tipo':  'voz',
                    'texto': ' '.join(texto_acumulado)
                })
                texto_acumulado = []

            contenido  = match.group(1).strip()
            instruccion = interpretar_comando(contenido)
            if instruccion:
                instrucciones.append(instruccion)
        else:
            texto_acumulado.append(linea)

    if texto_acumulado:
        instrucciones.append({
            'tipo':  'voz',
            'texto': ' '.join(texto_acumulado)
        })

    return instrucciones


def interpretar_comando(contenido):

    # ── CLIP ─────────────────────────────────────────────────────
    match_clip = re.match(r'clip:\s*(.+?),\s*(\d+:\d+)-(\d+:\d+)', contenido)
    if match_clip:
        fuente    = match_clip.group(1).strip()
        inicio    = tiempo_a_segundos(match_clip.group(2))
        fin       = tiempo_a_segundos(match_clip.group(3))
        es_youtube = fuente.startswith('http')
        return {
            'tipo':       'clip',
            'fuente':     fuente,
            'inicio':     inicio,
            'fin':        fin,
            'es_youtube': es_youtube
        }

    # ── IMAGEN ───────────────────────────────────────────────────
    match_imagen = re.match(r'imagen:\s*(.+?),\s*([\d.]+)s?', contenido)
    if match_imagen:
        return {
            'tipo':     'imagen',
            'archivo':  match_imagen.group(1).strip(),
            'duracion': float(match_imagen.group(2))
        }

    # ── SFX ──────────────────────────────────────────────────────
    match_sfx = re.match(r'sfx:\s*(.+)', contenido)
    if match_sfx:
        return {
            'tipo':   'sfx',
            'nombre': match_sfx.group(1).strip()
        }

    # ── PAUSA ────────────────────────────────────────────────────
    match_pausa = re.match(r'pausa:\s*([\d.]+)s?', contenido)
    if match_pausa:
        return {
            'tipo':     'pausa',
            'duracion': float(match_pausa.group(1))
        }

    # ── MÚSICA ───────────────────────────────────────────────────
    match_musica = re.match(r'musica:\s*(.+)', contenido)
    if match_musica:
        return {
            'tipo':   'musica',
            'nombre': match_musica.group(1).strip()
        }

    print(f"⚠️  Comando no reconocido: {{{contenido}}}")
    return None


def tiempo_a_segundos(tiempo_str):
    partes   = tiempo_str.strip().split(':')
    minutos  = int(partes[0])
    segundos = int(partes[1])
    return float(minutos * 60 + segundos)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("💡 Uso: python parser_guion.py ep02")
    else:
        resultado = parsear_guion(sys.argv[1])
        print(f"\n📋 INSTRUCCIONES ({len(resultado)} total):\n")
        for i, inst in enumerate(resultado, 1):
            print(f"  {i}. {inst}")