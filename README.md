<p align="center">
  <img src="core/static/img/logo.png" alt="Remodelaciones Muñoz - Estuco Premium" width="160">
</p>

<h1 align="center">EST MUÑOZ</h1>

<p align="center">
  Sistema de gestión (ERP) para un negocio de materiales de construcción:<br>
  compras, inventario, ventas y contabilidad básica, hecho con Python y Django.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white">
  <img alt="Django" src="https://img.shields.io/badge/Django-6.0-092E20?logo=django&logoColor=white">
  <img alt="Tailwind CSS" src="https://img.shields.io/badge/Tailwind_CSS-38B2AC?logo=tailwindcss&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white">
</p>

![Panel principal](docs/img/panel.png)

## Contenido

- [Funcionalidades](#funcionalidades)
- [Capturas](#capturas)
- [Tecnologías](#tecnologías)
- [Instalación](#instalación)
- [Uso](#uso)
- [Comandos útiles](#comandos-útiles)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Pruebas](#pruebas)
- [Créditos](#créditos)

## Funcionalidades

| Módulo | Qué hace |
|---|---|
| **Usuarios y roles** | Inicio de sesión y permisos por módulo: sin acceso, solo lectura, o lectura y escritura. |
| **Materiales, proveedores y clientes** | Crear, editar, eliminar, filtrar y exportar a CSV. Carga masiva desde un archivo CSV con plantilla descargable. |
| **Compras** | Orden de compra → recepción de mercancía (parcial o total, por bodega) → factura con asiento contable automático. |
| **Inventario** | Existencias por bodega con costo promedio ponderado, historial de movimientos, traslados entre bodegas, pérdidas, uso interno con centro de costo y ajustes. Consulta de existencias por fecha. |
| **Ventas** | Órdenes de venta que **reservan** existencias, con disponible, costo promedio y margen calculados en vivo por línea. |
| **Contabilidad** | Plan de cuentas, centros de costo y asientos automáticos (compras, pérdidas y uso interno). |
| **Tasas de cambio** | Descarga automática de tasas (Frankfurter) y de la **TRM oficial** de Colombia (datos.gov.co) para valorizar el inventario en USD. |

Otras características:
- **Idioma y formatos:** interfaz en español, con fechas y números en formato colombiano (1.234,56).
- **Validaciones:** no permite sacar ni vender más de lo disponible, ni recibir o facturar más de lo pedido.
- **Operaciones seguras:** si una operación falla a mitad de camino, se deshace completa y no deja registros a medias.

## Capturas

| Inicio de sesión | Órdenes de compra |
|---|---|
| ![Inicio de sesión](docs/img/login.png) | ![Órdenes de compra](docs/img/compras.png) |

| Existencias (físico, reservado, disponible) | Movimientos de inventario |
|---|---|
| ![Existencias](docs/img/existencias.png) | ![Movimientos](docs/img/movimientos.png) |

| Nueva orden de venta (margen en vivo) | Órdenes de venta |
|---|---|
| ![Nueva orden de venta](docs/img/nueva_venta.png) | ![Órdenes de venta](docs/img/ventas.png) |

## Tecnologías

- **Backend:** Python 3.12+, Django 6.0
- **Frontend:** plantillas de Django, Tailwind CSS (CDN) y JavaScript sin frameworks
- **Base de datos:** SQLite en desarrollo
- **Librerías:** `requests` (tasas de cambio), `python-dotenv` (configuración)

## Instalación

Requisitos: Python 3.12 o superior y Git.

```bash
# 1. Clonar el repositorio
git clone https://github.com/salinascarlos-rgb/est_mu-oz.git
cd est_mu-oz

# 2. Crear y activar el entorno virtual
python3 -m venv .venv
source .venv/bin/activate          # En Windows: .venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar las variables de entorno
cp .env.example .env
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
#    Copie la clave generada en DJANGO_SECRET_KEY dentro del archivo .env

# 5. Crear la base de datos y cargar los datos base
python3 manage.py migrate
python3 manage.py seed_data

# 6. Crear el usuario administrador
python3 manage.py createsuperuser

# 7. Iniciar el servidor
python3 manage.py runserver
```

Abra http://127.0.0.1:8000.

### Asignar permisos al administrador

Los módulos se muestran según el **rol** del usuario. Después de crear el superusuario:

1. Entre a http://127.0.0.1:8000/admin con ese usuario.
2. Vaya a **Usuarios → Roles de usuario → Agregar**.
3. Elija su usuario y el rol **Administrador** (lo crea `seed_data`). Guarde.

Para otros usuarios, cree roles en **Usuarios → Roles** con el nivel de cada módulo: `0` sin acceso, `1` solo lectura, `2` lectura y escritura.

## Uso

Flujo típico:

1. **Configure los catálogos:** bodegas en el admin (*Inventario → Bodegas*); materiales, proveedores y clientes desde sus pantallas o con carga masiva CSV.
2. **Compras:** cree una orden de compra, registre la recepción indicando la bodega y luego la factura. Cada recepción suma al inventario y cada factura genera su asiento contable.
3. **Inventario:** consulte existencias, haga traslados entre bodegas y registre pérdidas o uso interno.
4. **Ventas:** cree órdenes de venta. El sistema muestra el disponible y el margen, y reserva las existencias.

## Comandos útiles

| Comando | Para qué sirve |
|---|---|
| `python3 manage.py seed_data` | Carga los datos base: estados, tipos de movimiento, cuentas contables, unidades, centros de costo y rol Administrador. Se puede correr varias veces. |
| `python3 manage.py update_exchange_rates` | Descarga las tasas de cambio que faltan. |
| `python3 manage.py sync_stock` | Genera la foto diaria de existencias valorizada en USD. |
| `python3 manage.py test` | Ejecuta las pruebas automáticas. |

Las tasas y la foto diaria también se actualizan solas en segundo plano al abrir el panel principal, como máximo cada 30 minutos.

### Variables de entorno (`.env`)

| Variable | Descripción | Valor por defecto |
|---|---|---|
| `DJANGO_SECRET_KEY` | Clave secreta de Django (obligatoria) | — |
| `DJANGO_DEBUG` | Modo de desarrollo. Debe ser `False` en un servidor | `False` |
| `DJANGO_ALLOWED_HOSTS` | Dominios permitidos, separados por comas | `localhost,127.0.0.1` |
| `BASE_CURRENCY` | Moneda base para valorizar el inventario | `USD` |
| `BACKGROUND_TASKS_ENABLED` | Tareas automáticas al abrir el panel | `True` |

## Estructura del proyecto

```
est_mu-oz/
├── est_muñoz/        # Configuración del proyecto (settings, urls)
├── core/             # Panel principal, monedas, tasas de cambio, comandos
├── users/            # Usuarios, roles e inicio de sesión
├── materials/        # Materiales, unidades y tipos de material
├── suppliers/        # Proveedores
├── customers/        # Clientes
├── purchases/        # Órdenes de compra, recepciones y facturas
├── inventory/        # Bodegas, movimientos, existencias, traslados
├── sales/            # Órdenes de venta y reservas
├── accounting/       # Plan de cuentas, asientos y centros de costo
└── docs/img/         # Capturas del README
```

Cada módulo sigue la estructura de Django (`models.py`, `views.py`, `urls.py`, `templates/`). La lógica de negocio más compleja está en `services.py` (`inventory`, `sales`) y en `core/exchange_rates.py`.

## Pruebas

```bash
python3 manage.py test
```

El proyecto tiene 57 pruebas. Cubren el flujo completo de compras, inventario, ventas, tasas de cambio y las pantallas de materiales, proveedores y clientes, incluidos los permisos por rol.

## Créditos

- Basado en la serie [**Crea tu ERP desde cero con Python y Django**](https://www.youtube.com/playlist?list=PLGQSYoAPO2ZHQr_EEWyYGTNIKwEi4JzMg) de *Aprende con JM*, adaptado y ampliado para un negocio real en Colombia (TRM, formatos locales, interfaz en español, validaciones adicionales).
- Desarrollado por **Carlos Daniel Salinas Muñoz**, estudiante de Tecnología en Desarrollo de Software, Universidad del Valle (sede Yumbo).
