import subprocess
import sys

def instalar_paquetes():
    paquetes = [
        'scikit-learn',
        'pandas', 
        'numpy',
        'matplotlib',
        'seaborn'
    ]
    
    for paquete in paquetes:
        try:
            __import__(paquete.replace('-', '_'))
            print(f"✓ {paquete} ya está instalado")
        except ImportError:
            print(f"Instalando {paquete}...")
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', paquete])

if __name__ == "__main__":
    instalar_paquetes()
    print("\n¡Todas las dependencias están instaladas!")