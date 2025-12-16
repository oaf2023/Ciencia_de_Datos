# Propuesta de Cifrado y Gestión de Claves - Sistema Hashados

**Fecha:** 16/12/2025

---

## 🔐 Objetivo
Agregar cifrado AES-256 opcional para archivos sensibles (control.jsonl, alertas.json, backups, diferencias) con gestión flexible de claves.

---

## 1. Archivo de claves: `password.json`
- Ubicación configurable: local, red, nube (OneDrive, Google Drive, S3, Azure Blob, etc.)
- Ruta configurable por variable de entorno: `HASH_PASSWORDS_PATH`
- Ejemplos de rutas:
  - Local: `C:/Ciencia de Datos/seguridad/password.json`
  - OneDrive: `C:/Users/usuario/OneDrive/password.json`
  - Google Drive: `/mnt/gdrive/password.json`
  - S3: `s3://mi-bucket/password.json`

## 2. Estructura del archivo `password.json`
- Clave única:
  ```json
  { "master": "clave_encriptada_base64" }
  ```
- Claves por archivo:
  ```json
  {
    "control.jsonl": "clave1_encriptada_base64",
    "alertas.json": "clave2_encriptada_base64",
    "backups/backup_20251216.jsonl": "clave3_encriptada_base64"
  }
  ```
- Soporta ambas modalidades: si solo hay "master", todos usan la misma clave; si hay claves por archivo, cada uno usa la suya.

## 3. Configuración flexible
- `HASH_PASSWORDS_PATH` (ruta local, red, nube)
- `HASH_PASSWORDS_MODE` (`unique` o `per_file`)
- `HASH_PASSWORDS_ALLOW_EDIT` (`true` para permitir modificar claves desde el sistema)

## 4. Gestión de claves
- Agregar/rotar clave
- Historial de claves (opcional, para descifrar archivos viejos)
- Permisos colaborador: compartir solo la clave de un archivo específico

## 5. Visualización y edición
- Script/comando para listar, agregar, rotar y eliminar claves
- Opción de ver para qué archivos hay claves y cuándo fueron usadas

## 6. Soporte para archivos históricos
- Si un archivo fue cifrado con una clave antigua, el sistema puede buscar en el historial de claves para descifrarlo.

## 7. Integración
- Módulo `key_manager.py` para gestión de claves
- Integración con cifrado/descifrado en el sistema
- Documentar en README y en el documento del proyecto

---

**Estado:** _Pendiente de implementación_

**Notas:**
- Compatible con AES-256 (Fernet, cryptography)
- Soporte para rutas de nube/local
- Password nunca se guarda en disco
- Rotación y edición de claves soportada
- Cumplimiento normativo (GDPR, SOX)
