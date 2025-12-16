"""
Módulo de Notificaciones por Email - Sistema de Hashing
Versión 2.1.0

Envía alertas por email cuando se detectan modificaciones en datos.
Configuración opcional mediante config_tablas.json.

Autor: Ciencia de Datos
Fecha: 16 de diciembre de 2025
"""

import smtplib
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class NotificadorEmail:
    """
    Envía notificaciones por email cuando se detectan modificaciones.
    
    Configuración en config_tablas.json:
        {
          "notificaciones": {
            "email_enabled": true,
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "tu_email@gmail.com",
            "smtp_password": "tu_password_app",
            "destinatarios": ["admin@empresa.com", "dataops@empresa.com"],
            "asunto_plantilla": "[ALERTA] Modificación detectada: {tabla} - {pais}"
          }
        }
    
    Uso:
        >>> notificador = NotificadorEmail()
        >>> notificador.enviar_alerta_modificacion(
        ...     pais="Chile",
        ...     tabla="Ventas",
        ...     resultado={'verificacion': {...}}
        ... )
    """
    
    def __init__(
        self, 
        config_path: Optional[str] = None,
        config_dict: Optional[Dict] = None
    ):
        """
        Inicializa el notificador con configuración.
        
        Args:
            config_path (Optional[str]): Ruta al archivo de configuración (legacy)
            config_dict (Optional[Dict]): Diccionario de configuración (preferido)
                                         Si se proporciona, tiene prioridad sobre config_path
        
        Ejemplo config_dict:
            {
                'email_enabled': True,
                'smtp_server': 'smtp.gmail.com',
                'smtp_port': 587,
                'smtp_user': 'user@gmail.com',
                'smtp_password': 'password',
                'destinatarios': ['admin@empresa.com'],
                'asunto_plantilla': '[ALERTA] {tabla} - {pais}'
            }
        """
        if config_dict:
            # Usar configuración por diccionario (config.py centralizada)
            self.config = config_dict
            self.config_path = None
        elif config_path:
            # Legacy: cargar desde archivo
            self.config_path = Path(config_path)
            self.config = self._cargar_config()
        else:
            # Default: buscar en ubicación estándar
            self.config_path = Path("C:/Ciencia de Datos/hashados/config_tablas.json")
            self.config = self._cargar_config()
        
        self.enabled = self.config.get('email_enabled', False)
        
        if self.enabled:
            logger.info("✉️ Notificaciones por email HABILITADAS")
        else:
            logger.info("✉️ Notificaciones por email DESHABILITADAS (config)")
    
    def _cargar_config(self) -> Dict:
        """Carga configuración de notificaciones desde config_tablas.json."""
        if not self.config_path or not self.config_path.exists():
            logger.warning(f"Archivo de config no encontrado: {self.config_path}")
            return {}
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config_completo = json.load(f)
                return config_completo.get('notificaciones', {})
        except Exception as e:
            logger.error(f"Error al cargar config de notificaciones: {e}")
            return {}
    
    def enviar_alerta_modificacion(
        self,
        pais: str,
        tabla: str,
        resultado: Dict,
        diferencias_path: Optional[Path] = None
    ) -> bool:
        """
        Envía email de alerta cuando se detecta modificación.
        
        Args:
            pais (str): País afectado
            tabla (str): Tabla modificada
            resultado (Dict): Resultado de procesar_tabla()
            diferencias_path (Optional[Path]): Ruta al reporte de diferencias
        
        Returns:
            bool: True si se envió correctamente, False si falló o está deshabilitado
        
        Ejemplo:
            >>> resultado = controlador.procesar_tabla(...)
            >>> if resultado['verificacion']['resultado'] == 'MODIFICADO':
            ...     notificador.enviar_alerta_modificacion(
            ...         pais="Chile",
            ...         tabla="Ventas",
            ...         resultado=resultado
            ...     )
        """
        if not self.enabled:
            logger.debug("Notificaciones deshabilitadas - No se envía email")
            return False
        
        try:
            # Construir mensaje
            asunto = self.config.get(
                'asunto_plantilla',
                '[ALERTA] Modificación detectada: {tabla} - {pais}'
            ).format(tabla=tabla, pais=pais)
            
            cuerpo_html = self._construir_cuerpo_email(
                pais=pais,
                tabla=tabla,
                resultado=resultado,
                diferencias_path=diferencias_path
            )
            
            # Enviar email
            self._enviar_email(
                asunto=asunto,
                cuerpo_html=cuerpo_html,
                destinatarios=self.config.get('destinatarios', [])
            )
            
            logger.info(f"✅ Email enviado: {asunto}")
            return True
        
        except Exception as e:
            logger.error(f"❌ Error al enviar email: {e}")
            return False
    
    def _construir_cuerpo_email(
        self,
        pais: str,
        tabla: str,
        resultado: Dict,
        diferencias_path: Optional[Path]
    ) -> str:
        """Construye HTML del cuerpo del email."""
        verificacion = resultado.get('verificacion', {})
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .alerta {{ background-color: #fff3cd; padding: 20px; border-left: 5px solid #ffc107; }}
                .info {{ background-color: #d1ecf1; padding: 15px; margin: 10px 0; }}
                .metrica {{ display: inline-block; margin: 10px 20px 10px 0; }}
                .label {{ font-weight: bold; color: #555; }}
                .valor {{ color: #000; font-size: 18px; }}
            </style>
        </head>
        <body>
            <div class="alerta">
                <h2>⚠️ Modificación Detectada en Datos Históricos</h2>
                <p><strong>País:</strong> {pais}</p>
                <p><strong>Tabla:</strong> {tabla}</p>
                <p><strong>Estado:</strong> {verificacion.get('resultado', 'DESCONOCIDO')}</p>
            </div>
            
            <div class="info">
                <h3>📊 Métricas</h3>
                <div class="metrica">
                    <span class="label">Total Registros:</span>
                    <span class="valor">{resultado.get('total_registros', 'N/A'):,}</span>
                </div>
                <div class="metrica">
                    <span class="label">Versión:</span>
                    <span class="valor">{resultado.get('version', 'N/A')}</span>
                </div>
                <div class="metrica">
                    <span class="label">Hash Nuevo:</span>
                    <span class="valor">{resultado.get('hash_nuevo', 'N/A')[:16]}...</span>
                </div>
            </div>
            
            <div class="info">
                <h3>🔍 Mensaje</h3>
                <p>{verificacion.get('mensaje', 'Sin mensaje')}</p>
            </div>
            
            <div class="info">
                <h3>✅ Acción Recomendada</h3>
                <p>{verificacion.get('accion_recomendada', 'Revisar logs')}</p>
            </div>
        """
        
        if diferencias_path:
            html += f"""
            <div class="info">
                <h3>📄 Reporte de Diferencias</h3>
                <p>Archivo generado: <code>{diferencias_path}</code></p>
                <p>Revisar el archivo para ver cambios detallados fila por fila.</p>
            </div>
            """
        
        html += """
            <hr>
            <p style="color: #666; font-size: 12px;">
                Sistema de Control de Integridad con Hashing v2.1.0<br>
                Ciencia de Datos - 2025
            </p>
        </body>
        </html>
        """
        
        return html
    
    def _enviar_email(
        self,
        asunto: str,
        cuerpo_html: str,
        destinatarios: List[str]
    ):
        """Envía email via SMTP."""
        if not destinatarios:
            logger.warning("No hay destinatarios configurados - Email no enviado")
            return
        
        # Configuración SMTP
        smtp_server = self.config.get('smtp_server')
        smtp_port = self.config.get('smtp_port', 587)
        smtp_user = self.config.get('smtp_user')
        smtp_password = self.config.get('smtp_password')
        
        if not all([smtp_server, smtp_user, smtp_password]):
            logger.error("Configuración SMTP incompleta - Revisar config_tablas.json")
            return
        
        # Crear mensaje
        mensaje = MIMEMultipart('alternative')
        mensaje['Subject'] = asunto
        mensaje['From'] = smtp_user
        mensaje['To'] = ', '.join(destinatarios)
        
        # Adjuntar HTML
        parte_html = MIMEText(cuerpo_html, 'html')
        mensaje.attach(parte_html)
        
        # Enviar
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(mensaje)
        
        logger.info(f"Email enviado a {len(destinatarios)} destinatario(s)")
    
    def test_configuracion(self) -> Dict:
        """
        Prueba la configuración de email sin enviar mensaje real.
        
        Returns:
            Dict: Estado de la configuración
        
        Ejemplo:
            >>> notificador = NotificadorEmail()
            >>> status = notificador.test_configuracion()
            >>> print(status)
        """
        status = {
            'enabled': self.enabled,
            'config_path': str(self.config_path),
            'smtp_server': self.config.get('smtp_server', 'NO CONFIGURADO'),
            'smtp_port': self.config.get('smtp_port', 'NO CONFIGURADO'),
            'smtp_user': self.config.get('smtp_user', 'NO CONFIGURADO'),
            'destinatarios': self.config.get('destinatarios', []),
            'num_destinatarios': len(self.config.get('destinatarios', [])),
            'config_completa': all([
                self.config.get('smtp_server'),
                self.config.get('smtp_user'),
                self.config.get('smtp_password'),
                self.config.get('destinatarios')
            ])
        }
        
        return status
