import numpy as np
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest

# Cargar datos
carros = np.loadtxt("mes_20251016_112238.csv", delimiter=";")
print("Cargo")
resultados = np.zeros((3, carros.shape[0]))  # Corregido: usar shape[0], no size//2

# Bosques de Aislamiento con diferente contaminación
c = [0.001, 0.05, 0.1]  # ¡0.0 ya no es válido!
for i in range(len(c)):
    modelo = IsolationForest(contamination=c[i], random_state=42).fit(carros)
    resultados[i] = modelo.predict(carros)

# Graficar datos anómalos 
plt.set_cmap("jet")
fig = plt.figure(figsize=(13, 4))
for i in range(len(c)):    
    ax = fig.add_subplot(1, 3, i+1)
    # Puntos anómalos
    anomalias = carros[resultados[i] == -1]
    ax.scatter(anomalias[:, 0], anomalias[:, 1], c="skyblue", marker="s", s=500)
    # Todos los puntos
    ax.scatter(carros[:, 0], carros[:, 1], c=range(len(carros)), marker="x", s=500, alpha=0.6)
    ax.set_title(f"Contaminación: {c[i]:.3f}", size=18, color="purple")
    ax.set_ylabel("Precio ($)", size=10)
    ax.set_xlabel("Kms recorridos", size=14)

plt.tight_layout()
plt.show()