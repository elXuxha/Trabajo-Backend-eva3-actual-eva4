# ENDPOINTS_CONEXION.md
## Guía de Conexión Externa — Music Pro (Sucursales · API v1)

Documentación de la **API externa `/api/v1/`** para integración entre sistemas partners (Bodega, Transporte, Pagos u otra Sucursal). La API interna del frontend se mantiene separada en `/api/v0/`.

### Detalles de Conexión
* **URL Base local (por defecto):** `http://127.0.0.1:8000/`
* **URL Base en paralelo (si ya usas el puerto 8000):** `http://127.0.0.1:8001/`
* **Autenticación:** JWT Bearer Token (`Authorization: Bearer <access>`). Obtener token vía `POST /api/v1/auth/login/`.
* **Formato de listados (`GET`):** Respuesta paginada DRF (`count`, `next`, `previous`, `results`, 20 ítems por página).

### Credenciales Locales de Prueba (`python create_users.py`)
* **Staff / Admin (permite escritura `201 Created`):** `admin` / `admin123`
* **Cliente (solo lectura, útil para validar `403 Forbidden` en `POST`):** `cliente1` / `cliente123`

### Endpoints `/api/v1/` (Integración Externa)

| Método | Ruta | Permiso Requerido | Descripción |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/login/` | Público | Emite tokens JWT (`access` y `refresh`). |
| `POST` | `/api/v1/auth/refresh/` | Público | Renueva el token `access`. |
| `GET` | `/api/v1/productos/` | JWT Autenticado | Lista productos reales desde MySQL. Filtros: `?sku=`, `?category=`, `?is_active=`, `?min_stock=`. |
| `GET` | `/api/v1/productos/<int:pk>/` | JWT Autenticado | Detalle y stock de un producto por ID. |
| `POST` | `/api/v1/operaciones/` | JWT + **Staff** | Registra una `reserva` o `reposicion` en MySQL y actualiza stock de forma atómica (`201 Created`). |
| `GET` | `/api/v1/operaciones/` | JWT Autenticado | Lista operaciones externas persistidas. Filtros: `?sistema_origen=` y `?folio=`. |

### Endpoints `/api/v1/integracion/` (Consumo desde Partner - Sucursal/Rodrigo)

| Método | Ruta | Permiso Requerido | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/integracion/productos/` | JWT Autenticado | Lista productos del partner (Sucursal). Filtro opcional: `?sku=`. |
| `GET` | `/api/v1/integracion/stock-critico/` | JWT Autenticado | Lista productos con stock crítico del partner. |
| `GET` | `/api/v1/integracion/operaciones/` | JWT Autenticado | Lista operaciones del partner. Filtro opcional: `?sistema_origen=`. |
| `POST` | `/api/v1/integracion/operaciones/` | JWT + **Staff** | Crea reserva/reposición en el partner (puerto 8001). Requiere: `producto_id`, `tipo` (`reserva`/`reposicion`), `cantidad > 0`. |

### Variables de Configuración (en `settings.py`)

| Variable | Default | Descripción |
| :--- | :--- | :--- |
| `PARTNER_API_URL` | `http://127.0.0.1:8001/api/v1` | URL base de la API del partner (sin trailing slash). |
| `PARTNER_API_USER` | `admin_sucursal` | Usuario para autenticación con el partner. |
| `PARTNER_API_PASS` | `admin123` | Contraseña para autenticación con el partner. |
| `PARTNER_API_TIMEOUT` | `5` (segundos) | Tiempo máximo de espera para conexiones al partner. |

### Ejemplos de JSON

**1. Login (`POST /api/v1/auth/login/`):**
~~~json
{
  "username": "admin",
  "password": "admin123"
}
~~~

**2. Registrar operación externa — Request (`POST /api/v1/integracion/operaciones/`):**
~~~json
{
  "producto_id": 1,
  "tipo": "reserva",
  "cantidad": 2,
  "sistema_origen": "musicpro_central",
  "referencia_externa": "ORD-100"
}
~~~
*(Valores válidos para `tipo`: `"reserva"` descuenta stock; `"reposicion"` suma stock. `sistema_origen` por defecto es `"musicpro_central"`.)*

**3. Registrar operación externa — Response (`201 Created`):**
~~~json
{
  "folio": "EXT-20261209-3F47AF98",
  "producto_id": 1,
  "sku": "STR-000000",
  "tipo": "reserva",
  "cantidad": 2,
  "sistema_origen": "musicpro_central",
  "referencia_externa": "ORD-100",
  "stock_anterior": 5,
  "stock_actual": 3,
  "creado_por": "admin",
  "created_at": "2026-12-09T17:03:46.701113-03:00"
}
~~~

### Códigos HTTP Clave
* `200 OK`: Consulta `GET` o login/refresh exitoso.
* `201 Created`: Operación externa validada y persistida en MySQL (o creada en el partner).
* `400 Bad Request`: Datos inválidos, stock insuficiente en una `reserva`, o campos faltantes en POST a `/integracion/operaciones/`.
* `403 Forbidden`: Token válido, pero el usuario no es staff (`is_staff=False`).
* `401 Unauthorized`: Falta el header `Authorization: Bearer <token>` o el token expiró.
* `502 Bad Gateway`: Error del partner (código 4xx devuelto por la API externa).
* `503 Service Unavailable`: Conexión fallida con el partner o tiempo de espera agotado.

### Cómo levantar solo el Backend en otro PC
1. Iniciar MySQL (WampServer / XAMPP) y crear la base de datos `musicpro`.
2. Crear entorno virtual, instalar dependencias, migrar y cargar usuarios de prueba:
~~~bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python create_users.py
~~~
3. Levantar el servidor (usa puerto `8001` si tu propio backend corre en el `8000`):
~~~bash
python manage.py runserver 8001
~~~
