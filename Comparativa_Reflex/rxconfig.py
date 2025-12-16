"""
Configuración de Reflex para la aplicación de Comparación de Facturación.
"""

import reflex as rx

config = rx.Config(
    app_name="comparativa_reflex",  # Coincide con la carpeta comparativa_reflex/
    
    # Configuración de servidor
    api_url="http://localhost:8080",
    frontend_port=3000,
    backend_port=8080,
    
    # Database (opcional, para session management)
    db_url="sqlite:///reflex.db",
    
    # Entorno
    env=rx.Env.DEV,
    
    # Configuración de compilación
    tailwind={},
    
    # Timeout
    timeout=300,
    
    # CORS (para producción, ajustar)
    cors_allowed_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
)
