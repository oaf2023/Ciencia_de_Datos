# ============================================================
# Nombre: generador_estilo_futurista.py
# Fecha: 2025-12-11
# Utilidad:
#   Generar una obra visual en estilo futurista tipo “neón”
#   inspirada en la imagen provista por el usuario, utilizando
#   curvas paramétricas, gradientes y efectos de profundidad.
#
# API: No utiliza API externa.
#
# Ejemplo de uso:
#   python generador_estilo_futurista.py
#   Resultado: genera una imagen "render_futurista.png"
#
# Descripción:
#   Crea líneas curvas con estética 3D, colores neón y movimiento
#   dinámico. Si Python > 3.13, renderiza en modo concurrente.
# ============================================================

import sys
import numpy as np
import matplotlib.pyplot as plt
from concurrent.futures import ThreadPoolExecutor

# ================= Bandera de concurrencia ==================
USE_CONCURRENCY: bool = (
    sys.version_info.major == 3
    and sys.version_info.minor > 13
)

# ------------------------------------------------------------
# Función que genera una curva paramétrica con estilo futurista
# ------------------------------------------------------------
def generar_curva(seed: int = 0):
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 2 * np.pi, 1500)

    # Curvas paramétricas tipo "stream" futurista
    x = np.cos(t * rng.uniform(0.5, 2.5)) * (1 + 0.4 * np.sin(t * 3))
    y = np.sin(t * rng.uniform(0.5, 2.5)) * (1 + 0.4 * np.cos(t * 4))

    # Color neón aleatorio dentro de la paleta
    colores = [
        (0.1, 0.8, 1.0),   # cian
        (1.0, 0.3, 0.5),   # magenta
        (1.0, 0.45, 0.1),  # naranja
        (0.8, 0.9, 1.0)    # blanco azulado
    ]
    color = colores[rng.integers(0, len(colores))]

    # Grosor variable
    lw = rng.uniform(1.5, 4.0)

    return x, y, color, lw

# ------------------------------------------------------------
# Renderizador principal
# ------------------------------------------------------------
def renderizar(n_lineas: int = 12):
    fig, ax = plt.subplots(figsize=(10, 10), dpi=300)
    ax.set_facecolor("black")

    seeds = range(n_lineas)

    if USE_CONCURRENCY:
        print("📌 Modo concurrente activado")
        with ThreadPoolExecutor() as executor:
            resultados = list(executor.map(generar_curva, seeds))
    else:
        print("📌 Modo secuencial (Python 3.13 o inferior)")
        resultados = [generar_curva(s) for s in seeds]

    # Dibujar todas las curvas
    for (x, y, color, lw) in resultados:
        plt.plot(
            x * np.random.uniform(1, 1.8), 
            y * np.random.uniform(1, 1.8),
            color=color, linewidth=lw, alpha=0.9
        )

    # Estética similar a la imagen futurista
    ax.set_xlim(-3, 3)
    ax.set_ylim(-3, 3)
    ax.axis("off")

    plt.tight_layout()
    plt.savefig("render_futurista.png", bbox_inches="tight", pad_inches=0)
    print("✅ Imagen generada: render_futurista.png")

# ------------------------------------------------------------
def main():
    renderizar()

if __name__ == "__main__":
    main()
