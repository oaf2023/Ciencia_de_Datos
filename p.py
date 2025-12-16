import subprocess

result = subprocess.run([
    "sqlcmd",
    "-S", r"IBMSQLN1\DynamicsChile",
    "-d", "GPCPR",
    "-U", "rdgp",
    "-P", "P3muGP@386x",
    "-i", "nuevo_pipeline.sql",
    "-o", r"C:\Ciencia de Datos\salida.csv",
    "-s", "|",
    "-W"
], capture_output=True, text=True)

if result.returncode != 0:
    print("Error:", result.stderr)
else:
    print("Éxito:", result.stdout)