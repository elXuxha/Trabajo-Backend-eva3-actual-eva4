import os
from typing import Optional, List, Dict, Any

import requests
from django.conf import settings


class PartnerClientError(Exception):
    """Excepción personalizada para errores de conexión con la API del partner."""
    pass


def _get_session() -> requests.Session:
    """Crea y configura una sesión reutilizable para requests."""
    session = requests.Session()
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    session.headers.update(headers)
    return session


def obtener_token_partner() -> Dict[str, str]:
    """Obtiene el token JWT de autenticación del partner."""
    url = f"{settings.PARTNER_API_URL}/auth/login/"
    
    payload = {
        "username": settings.PARTNER_API_USER,
        "password": settings.PARTNER_API_PASS,
    }

    try:
        session = _get_session()
        response = session.post(url, json=payload, timeout=settings.PARTNER_API_TIMEOUT)
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code in (400, 401):
            raise PartnerClientError(
                f"Autenticación fallida con el partner. HTTP {response.status_code}: "
                f"{response.text}"
            )
        else:
            raise PartnerClientError(
                f"Error inesperado en autenticación del partner. HTTP {response.status_code}: "
                f"{response.text}"
            )
    except requests.exceptions.ConnectionError as e:
        raise PartnerClientError(f"Conexión fallida con la API del partner ({settings.PARTNER_API_URL}): {e}")
    except requests.exceptions.Timeout as e:
        raise PartnerClientError(f"Tiempo de espera agotado al conectar con el partner: {e}")


def listar_productos_partner(sku: Optional[str] = None) -> List[Dict[str, Any]]:
    """Lista productos del partner (opcional filtro por SKU)."""
    url = f"{settings.PARTNER_API_URL}/productos/"
    
    params = {}
    if sku is not None:
        params["sku"] = sku

    try:
        session = _get_session()
        response = session.get(url, params=params, timeout=settings.PARTNER_API_TIMEOUT)
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code in (401, 403):
            raise PartnerClientError(
                f"Autenticación o autorización fallida al listar productos del partner. HTTP {response.status_code}"
            )
        else:
            raise PartnerClientError(
                f"Error al listar productos del partner. HTTP {response.status_code}: "
                f"{response.text[:200]}"
            )
    except requests.exceptions.ConnectionError as e:
        raise PartnerClientError(f"Conexión fallida con la API del partner ({settings.PARTNER_API_URL}): {e}")
    except requests.exceptions.Timeout as e:
        raise PartnerClientError(f"Tiempo de espera agotado al conectar con el partner: {e}")


def listar_stock_critico_partner() -> List[Dict[str, Any]]:
    """Lista productos con stock crítico del partner."""
    url = f"{settings.PARTNER_API_URL}/productos/stock-critico/"

    try:
        session = _get_session()
        response = session.get(url, timeout=settings.PARTNER_API_TIMEOUT)
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code in (401, 403):
            raise PartnerClientError(
                f"Autenticación o autorización fallida al listar stock crítico del partner. HTTP {response.status_code}"
            )
        else:
            raise PartnerClientError(
                f"Error al listar stock crítico del partner. HTTP {response.status_code}: "
                f"{response.text[:200]}"
            )
    except requests.exceptions.ConnectionError as e:
        raise PartnerClientError(f"Conexión fallida con la API del partner ({settings.PARTNER_API_URL}): {e}")
    except requests.exceptions.Timeout as e:
        raise PartnerClientError(f"Tiempo de espera agotado al conectar con el partner: {e}")


def listar_operaciones_partner(sistema_origen: Optional[str] = None) -> List[Dict[str, Any]]:
    """Lista operaciones del partner (opcional filtro por sistema_origen)."""
    url = f"{settings.PARTNER_API_URL}/operaciones/"

    params = {}
    if sistema_origen is not None:
        params["sistema_origen"] = sistema_origen

    try:
        session = _get_session()
        response = session.get(url, params=params, timeout=settings.PARTNER_API_TIMEOUT)
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code in (401, 403):
            raise PartnerClientError(
                f"Autenticación o autorización fallida al listar operaciones del partner. HTTP {response.status_code}"
            )
        else:
            raise PartnerClientError(
                f"Error al listar operaciones del partner. HTTP {response.status_code}: "
                f"{response.text[:200]}"
            )
    except requests.exceptions.ConnectionError as e:
        raise PartnerClientError(f"Conexión fallida con la API del partner ({settings.PARTNER_API_URL}): {e}")
    except requests.exceptions.Timeout as e:
        raise PartnerClientError(f"Tiempo de espera agotado al conectar con el partner: {e}")


def crear_operacion_partner(
    producto_id: int,
    tipo: str,
    cantidad: int,
    referencia_externa: str = "INTEGRACION-MUSICPRO",
    sistema_origen: str = "musicpro_central"
) -> Dict[str, Any]:
    """Crea una operación (reserva/reposición) en el partner."""
    url = f"{settings.PARTNER_API_URL}/operaciones/"

    payload = {
        "producto_id": producto_id,
        "tipo": tipo,
        "cantidad": cantidad,
        "sistema_origen": sistema_origen,
        "referencia_externa": referencia_externa,
    }

    try:
        session = _get_session()
        response = session.post(url, json=payload, timeout=settings.PARTNER_API_TIMEOUT)
        
        if response.status_code == 201:
            return response.json()
        elif response.status_code in (400,):
            raise PartnerClientError(
                f"Datos inválidos para crear operación en el partner. HTTP {response.status_code}: "
                f"{response.text[:200]}"
            )
        elif response.status_code in (401, 403):
            raise PartnerClientError(
                f"Autenticación o autorización fallida al crear operación en el partner. HTTP {response.status_code}"
            )
        else:
            raise PartnerClientError(
                f"Error al crear operación en el partner. HTTP {response.status_code}: "
                f"{response.text[:200]}"
            )
    except requests.exceptions.ConnectionError as e:
        raise PartnerClientError(f"Conexión fallida con la API del partner ({settings.PARTNER_API_URL}): {e}")
    except requests.exceptions.Timeout as e:
        raise PartnerClientError(f"Tiempo de espera agotado al conectar con el partner: {e}")
