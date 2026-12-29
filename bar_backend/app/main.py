
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import logging
import atexit
from app import vistas
from app.vistas import chequear_y_notificar_examenes_vencidos, create_tables_and_seed_data
from app.reportes import enviar_reportes_mensuales
from conexion import engine, Base, get_db
import app.modelos as modelos
import app.schemas as schemas
from sqlalchemy.orm import Session
import os
logging.basicConfig()
logging.getLogger('apscheduler').setLevel(logging.DEBUG)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",           # desarrollo local
        "http://127.0.0.1:5173",
        "https://controlasbar.com",        # producción
        "https://www.controlasbar.com",    # por si usan www
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if os.path.exists("app/static"):
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(vistas.router)

# Hora de Colombia; si el servidor estaba ocupado, el trabajo aún corre hasta 12 h después
scheduler = BackgroundScheduler(
    timezone="America/Bogota",
    job_defaults={"coalesce": True, "misfire_grace_time": 12 * 3600},
)

scheduler.add_job(
    func=enviar_reportes_mensuales,
    trigger=CronTrigger(day=1, hour=3, minute=0, timezone="America/Bogota"),
    id='reportes_mensuales',
    replace_existing=True
)

scheduler.add_job(
    func=chequear_y_notificar_examenes_vencidos,
    trigger=CronTrigger(hour=2, minute=29, timezone="America/Bogota"),
    id='notificar_examenes_vencidos',
    replace_existing=True
)
scheduler.start()
print("Verificando y creando tablas en la base de datos 'valka'...")
Base.metadata.create_all(bind=engine)
print("¡Todas las tablas están listas! (incluyendo las nuevas de inventario)")
create_tables_and_seed_data()
atexit.register(lambda: scheduler.shutdown(wait=False))
def asegurar_permiso_venta_1x1():
    from sqlalchemy import inspect, text
    try:
        columnas = [c["name"] for c in inspect(engine).get_columns("administradores")]
        if "permiso_venta_1x1" in columnas:
            print("permiso_venta_1x1 ya existe")
            return
        if engine.dialect.name == "mysql":
            sql = "ALTER TABLE administradores ADD COLUMN permiso_venta_1x1 TINYINT(1) NOT NULL DEFAULT 1"
        else:
            sql = "ALTER TABLE administradores ADD COLUMN permiso_venta_1x1 BOOLEAN NOT NULL DEFAULT 1"
        with engine.begin() as conn:
            conn.execute(text(sql))
        print("Columna permiso_venta_1x1 creada")
    except Exception as e:
        print("No se pudo crear permiso_venta_1x1:", e)

asegurar_permiso_venta_1x1()