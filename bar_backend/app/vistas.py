import calendar
from datetime import date, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from multiprocessing import get_context
import os
import pytz
from app.websockets import manager
import secrets
from passlib.context import CryptContext
from app.correo import enviar_email_tarea
from app.send_email import send_email 
import smtplib
from app.websockets import notify_bar
from sqlite3 import IntegrityError
from typing import Dict, List, Optional
from fastapi import APIRouter, File, Form, Query, Request, UploadFile, WebSocket
from sqlalchemy import desc, func
from sqlalchemy.exc import OperationalError
from app import schemas
from app import modelos
from conexion import engine
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from conexion import get_db

# === IMPORTS DE CLOUDINARY ===
from app.cloudinary_utils import (
    subir_imagen_a_cloudinary,
    eliminar_imagen_de_cloudinary,
    subir_pdf_a_cloudinary
)

from app.modelos import (
    Administrador, Bar, DetalleFactura, DetalleFacturaInventario, 
    Dueno, Factura, FacturaInventario, Gasto, GestorPrincipal, 
    Historial, Mujer, NotificacionExamenEnviada, Producto, 
    ProductoEliminado, Tarea, TurnoMujer, TurnoVenta
)

from app.schemas import (
    ActualizarCantidad, AdministradorCreate, AdministradorOut, AdministradorUpdate, 
    BarCreate, BarOut, BarUpdate, DetalleFacturaOut, DuenoCreate, DuenoOut, 
    DuenoUpdate, FacturaData, ForgotPasswordRequest, GestorPrincipalLoginRequest, 
    GestorPrincipalLoginResponse, GestorPrincipalOut, GestorPrincipalPasswordUpdate, 
    GestorPrincipalUpdate, HistorialOut, HistorialSimpleOut, HistorialWithProduct, 
    LoginRequest, LoginResponse, MujerCreate, MujerOut, MujerUpdate, 
    ProductoCreate, ProductoInfo, ProductoOut, ProductoUpdate, ResetPasswordRequest, 
    TareaCreate, TareaOut, generate_invoice_html, get_password_hash, GestorPasswordCheck
)

from fastapi import APIRouter, Depends, HTTPException, status

router = APIRouter(prefix="/api")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
COLOMBIA_TZ = pytz.timezone('America/Bogota')

@router.on_event("startup")
def verificar_conexion():
    try:
        with engine.connect() as conn:
            print("✅ Conexión exitosa a la base de datos.")
    except OperationalError as e:
        print("❌ Error de conexión:", e)
        raise RuntimeError("❌ No se pudo conectar a la base de datos.")

@router.post("/duenos", response_model=DuenoOut, status_code=status.HTTP_201_CREATED)
def crear_dueno(dueno: DuenoCreate, db: Session = Depends(get_db)):
    # Validar correo único
    if db.query(modelos.Dueno).filter(modelos.Dueno.correo == dueno.correo).first():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    # Validar nombre único
    if db.query(modelos.Dueno).filter(modelos.Dueno.nombre == dueno.nombre).first():
        raise HTTPException(status_code=400, detail="Ya existe un dueño con ese nombre")

    hashed_password = pwd_context.hash(dueno.contraseña)

    # SUBIR IMAGEN DEL DUEÑO A CLOUDINARY
    imagen_url = subir_imagen_a_cloudinary(dueno.imagen, carpeta="duenos")

    nuevo_dueno = modelos.Dueno(
        nombre=dueno.nombre,
        correo=dueno.correo,
        contraseña=hashed_password,
        imagen=imagen_url,
        estado=dueno.estado or "activo",
        telefono=dueno.telefono,
        cantidad_bares=dueno.cantidad_bares
    )
    db.add(nuevo_dueno)
    db.commit()
    db.refresh(nuevo_dueno)
    return nuevo_dueno

@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    if request.bar_id is None:
        dueno = db.query(Dueno).filter(Dueno.nombre == request.nombre).first()
        if not dueno:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        if dueno.estado == "inactivo":
            raise HTTPException(
                status_code=403,
                detail="Tu cuenta está bloqueada por falta de pago. Por favor, comunícate con servicio al cliente para reactivarla."
            )
        if not pwd_context.verify(request.contraseña, dueno.contraseña):
            raise HTTPException(status_code=401, detail="Contraseña incorrecta")
        return LoginResponse(
            id=dueno.id,
            nombre=dueno.nombre,
            correo=dueno.correo,
            tipo="dueno",
            telefono=dueno.telefono,
            imagen=dueno.imagen,
            foto=None,
            bar_id=None,
            dueno_id=None,
            bar_nombre=None
        )
    else:
        administrador = db.query(Administrador).filter(
            Administrador.nombre == request.nombre,
            Administrador.bar_id == request.bar_id
        ).first()
        if not administrador:
            raise HTTPException(
                status_code=404, 
                detail="Administrador no encontrado en este bar o credenciales incorrectas"
            )
        if not pwd_context.verify(request.contraseña, administrador.contraseña):
            raise HTTPException(status_code=401, detail="Contraseña incorrecta")
        bar = db.query(Bar).filter(Bar.id == administrador.bar_id).first()
        bar_nombre = bar.nombre if bar else None
        dueno_id = bar.dueno_id if bar else None
        return LoginResponse(
            id=administrador.id,
            nombre=administrador.nombre,
            correo=administrador.correo,
            tipo="administrador",
            telefono=administrador.telefono,
            imagen=None,
            foto=administrador.foto,
            bar_id=administrador.bar_id,
            dueno_id=dueno_id,
            bar_nombre=bar_nombre,
            # ── AGREGAR ESTO ──
            permisos={                          # ← nuevo campo opcional
                "ver_productos": administrador.permiso_ver_productos,
                "agregar_inventario": administrador.permiso_agregar_inventario,
                "generar_facturas": administrador.permiso_generar_facturas,
                "agregar_personal_femenino": administrador.permiso_agregar_personal_femenino,
                "venta_1x1": administrador.permiso_venta_1x1
            }

        )

@router.get("/bares/dueno/{dueno_id}", response_model=dict)
def obtener_bares_por_dueno(dueno_id: int, db: Session = Depends(get_db)):
    bares = db.query(Bar).filter(Bar.dueno_id == dueno_id).all()
    if not bares:
        return {"mensaje": "Este dueño no tiene bares registrados", "bares": []}
    lista_bares = [
        {
            "id": bar.id,
            "nombre": bar.nombre,
            "ubicacion": bar.ubicacion,
            "dueno_id": bar.dueno_id,
            "tipo": bar.tipo, 
            "imagen": bar.imagen,
        } 
        for bar in bares
    ]
    return {
        "mensaje": "Bares encontrados exitosamente",
        "bares": lista_bares
    }

@router.post("/crea_bares", response_model=dict)
async def crear_bar(bar: BarCreate, db: Session = Depends(get_db)):  # ← async para await notify_bar
    imagen_url = subir_imagen_a_cloudinary(bar.imagen, carpeta="bares")
    nuevo_bar = Bar(
        nombre=bar.nombre,
        ubicacion=bar.ubicacion,
        imagen=imagen_url,
        dueno_id=bar.dueno_id,
        tipo=bar.tipo 
    )
    db.add(nuevo_bar)
    db.commit()
    db.refresh(nuevo_bar)

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=nuevo_bar.id,  # Enviamos al nuevo bar (aunque aún no haya nadie conectado, es correcto)
        event_type="nuevo_bar_creado",
        data={
            "id": nuevo_bar.id,
            "nombre": nuevo_bar.nombre,
            "ubicacion": nuevo_bar.ubicacion,
            "imagen": nuevo_bar.imagen,
            "tipo": nuevo_bar.tipo,
            "dueno_id": nuevo_bar.dueno_id
        }
    )
    # Opcional: también notificar a todos los bares del dueño (si quieres que otros bares lo sepan)
    # Pero con uno basta por ahora.

    return {
        "mensaje": "Bar creado exitosamente",
        "bar": {
            "id": nuevo_bar.id,
            "nombre": nuevo_bar.nombre,
            "ubicacion": nuevo_bar.ubicacion,
            "imagen": nuevo_bar.imagen,
            "dueno_id": nuevo_bar.dueno_id,
            "tipo_local": nuevo_bar.tipo
        }
    }

@router.get("/dueno/{dueno_id}/info")
def info_dueno(dueno_id: int, db: Session = Depends(get_db)):
    dueno = db.query(Dueno).filter(Dueno.id == dueno_id).first()
    if not dueno:
        raise HTTPException(status_code=404, detail="Dueño no encontrado")
    bares_count = db.query(Bar).filter(Bar.dueno_id == dueno_id).count()
    return {
        "cantidad_permitida": dueno.cantidad_bares,
        "cantidad_actual": bares_count,
        "puede_crear_mas": bares_count < dueno.cantidad_bares
    }

# 5. ELIMINAR BAR (CRÍTICO - con todas las imágenes)
@router.delete("/bares_eliminar/{bar_id}", response_model=dict)
async def eliminar_bar(bar_id: int, db: Session = Depends(get_db)):  # ← async
    bar = db.query(Bar).filter(Bar.id == bar_id).first()
    if not bar:
        raise HTTPException(status_code=404, detail="Bar no encontrado")
    
    nombre_bar = bar.nombre
    dueno_id = bar.dueno_id  # Guardamos para notificar correctamente
    
    try:
        print(f"\n🗑️ ELIMINANDO BAR: {nombre_bar} (ID: {bar_id})")
        
        # 1. BORRAR IMAGEN DEL BAR
        if bar.imagen:
            print(f"   📸 Eliminando imagen del bar...")
            eliminar_imagen_de_cloudinary(bar.imagen)
        
        # 2. BORRAR IMÁGENES DE PRODUCTOS
        productos = db.query(Producto).filter(Producto.bar_id == bar_id).all()
        print(f"   🍾 Eliminando imágenes de {len(productos)} productos...")
        for prod in productos:
            if prod.imagen:
                eliminar_imagen_de_cloudinary(prod.imagen)
        
        # 3. BORRAR FOTOS DE ADMINISTRADORES
        admins = db.query(Administrador).filter(Administrador.bar_id == bar_id).all()
        print(f"   👔 Eliminando fotos de {len(admins)} administradores...")
        for admin in admins:
            if admin.foto:
                eliminar_imagen_de_cloudinary(admin.foto)
        
        # 4. BORRAR FOTOS DE MUJERES SI ES EL ÚNICO BAR DEL DUEÑO
        dueno = db.query(Dueno).filter(Dueno.id == bar.dueno_id).first()
        if dueno:
            cantidad_bares = db.query(Bar).filter(Bar.dueno_id == dueno.id).count()
            
            if cantidad_bares == 1:
                mujeres = db.query(Mujer).filter(Mujer.dueno_id == dueno.id).all()
                print(f"   💃 Eliminando fotos de {len(mujeres)} mujeres (último bar del dueño)...")
                for mujer in mujeres:
                    if mujer.foto:
                        eliminar_imagen_de_cloudinary(mujer.foto)
                    if mujer.foto_examen:
                        eliminar_imagen_de_cloudinary(mujer.foto_examen)
        
        # 5. ELIMINAR FACTURAS DE INVENTARIO MANUALMENTE
        facturas_inventario = db.query(FacturaInventario).filter(
            FacturaInventario.bar_id == bar_id
        ).all()
        print(f"   📄 Eliminando {len(facturas_inventario)} facturas de inventario...")
        for factura_inv in facturas_inventario:
            db.query(DetalleFacturaInventario).filter(
                DetalleFacturaInventario.factura_inventario_id == factura_inv.id
            ).delete()
        db.query(FacturaInventario).filter(FacturaInventario.bar_id == bar_id).delete()
        
        # 6. ELIMINAR EL BAR (cascade borra el resto)
        print(f"   🏢 Eliminando bar de la base de datos...")
        db.delete(bar)
        db.commit()
        
        print(f"✅ Bar '{nombre_bar}' y TODAS sus imágenes eliminadas exitosamente\n")
        
        # === NOTIFICACIÓN EN TIEMPO REAL ===
        # Notificamos a TODOS los bares del dueño (porque la lista de bares del dueño cambió)
        # Pero como no tenemos un "canal global por dueño", una buena práctica es notificar a cada bar restante
        # Alternativa simple: notificar al bar eliminado (aunque ya no exista, los clientes conectados a él lo recibirán antes de desconectarse)
        await notify_bar(
            bar_id=bar_id,  # Los clientes conectados a este bar_id recibirán el mensaje antes de que se cierre la conexión
            event_type="bar_eliminado",
            data={
                "bar_id": bar_id,
                "nombre": nombre_bar,
                "mensaje": f"El bar '{nombre_bar}' ha sido eliminado permanentemente."
            }
        )
        
        # Opcional: también podrías notificar a otros bares del mismo dueño si quieres actualizar su vista general
        # Pero con el mensaje al bar_id eliminado es suficiente por ahora.

        return {
            "mensaje": f"Bar '{nombre_bar}' y todas sus imágenes eliminadas exitosamente",
            "detalles": {
                "bar": nombre_bar,
                "productos_eliminados": len(productos),
                "administradores_eliminados": len(admins),
                "facturas_inventario_eliminadas": len(facturas_inventario)
            }
        }
        
    except Exception as e:
        db.rollback()
        print(f"❌ ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al eliminar: {str(e)}")

@router.put("/bares_actualizar/{bar_id}", response_model=dict)
async def editar_bar(bar_id: int, datos_bar: BarUpdate, db: Session = Depends(get_db)):  # ← async
    bar = db.query(Bar).filter(Bar.id == bar_id).first()
    if not bar:
        raise HTTPException(status_code=404, detail="No se encontró un bar con ese ID")

    if datos_bar.nombre is not None:
        bar.nombre = datos_bar.nombre
    if datos_bar.ubicacion is not None:
        bar.ubicacion = datos_bar.ubicacion
    if datos_bar.imagen is not None:
        bar.imagen = subir_imagen_a_cloudinary(datos_bar.imagen, carpeta="bares")

    db.commit()
    db.refresh(bar)

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=bar_id,
        event_type="bar_actualizado",
        data={
            "id": bar.id,
            "nombre": bar.nombre,
            "ubicacion": bar.ubicacion,
            "imagen": bar.imagen
        }
    )

    return {
        "mensaje": "Bar actualizado exitosamente",
        "bar": {
            "id": bar.id,
            "nombre": bar.nombre,
            "ubicacion": bar.ubicacion,
            "imagen": bar.imagen,
            "dueno_id": bar.dueno_id
        }
    }
@router.post("/mujeres", response_model=MujerOut)
async def crear_mujer(mujer: MujerCreate, db: Session = Depends(get_db)):
    # Subir foto solo si se envía
    foto_url = None
    if mujer.foto and len(mujer.foto) > 50:
        foto_url = subir_imagen_a_cloudinary(mujer.foto, carpeta="mujeres/fotos")

    # Subir examen solo si se envía
    foto_examen_url = None
    if mujer.foto_examen and len(mujer.foto_examen) > 50:
        foto_examen_url = subir_imagen_a_cloudinary(mujer.foto_examen, carpeta="mujeres/examenes")

    nueva_mujer = Mujer(
        nombre=mujer.nombre,
        fecha_agregado=datetime.now(COLOMBIA_TZ),
        documento=mujer.documento,
        telefono=mujer.telefono,
        foto=foto_url,
        agregado_por=mujer.agregado_por,
        fecha_examen=mujer.fecha_examen,
        foto_examen=foto_examen_url,
        dueno_id=mujer.dueno_id
    )
    
    db.add(nueva_mujer)
    db.commit()
    db.refresh(nueva_mujer)

    # Notificación
    bar_del_dueno = db.query(Bar).filter(Bar.dueno_id == mujer.dueno_id).first()
    if bar_del_dueno:
        await notify_bar(
            bar_id=bar_del_dueno.id,
            event_type="mujer_agregada",
            data={
                "id": nueva_mujer.id,
                "nombre": nueva_mujer.nombre,
                "foto": nueva_mujer.foto,
                "fecha_examen": nueva_mujer.fecha_examen.strftime("%d/%m/%Y") if nueva_mujer.fecha_examen else None
            }
        )

    return nueva_mujer

@router.delete("/mujeres_eliminar/{mujer_id}", response_model=dict)
async def eliminar_mujer(mujer_id: int, db: Session = Depends(get_db)):  # ← async
    mujer = db.query(Mujer).filter(Mujer.id == mujer_id).first()
    if not mujer:
        raise HTTPException(status_code=404, detail="Mujer no encontrada")
    
    # Borrar fotos de Cloudinary
    if mujer.foto:
        eliminar_imagen_de_cloudinary(mujer.foto)
    if mujer.foto_examen:
        eliminar_imagen_de_cloudinary(mujer.foto_examen)
    
    dueno_id = mujer.dueno_id  # Guardamos antes de borrar
    
    db.delete(mujer)
    db.commit()

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    bar_del_dueno = db.query(Bar).filter(Bar.dueno_id == dueno_id).first()
    if bar_del_dueno:
        await notify_bar(
            bar_id=bar_del_dueno.id,
            event_type="mujer_eliminada",
            data={
                "mujer_id": mujer_id,
                "nombre": mujer.nombre
            }
        )
    
    return {"mensaje": "Mujer eliminada correctamente"}
@router.put("/mujeres/{mujer_id}", response_model=MujerOut)
async def editar_mujer(mujer_id: int, actualizacion: MujerUpdate, db: Session = Depends(get_db)):  # ← async
    mujer = db.query(Mujer).filter(Mujer.id == mujer_id).first()
    if not mujer:
        raise HTTPException(status_code=404, detail="Mujer no encontrada")
    
    fecha_examen_anterior = mujer.fecha_examen
    update_data = actualizacion.dict(exclude_unset=True)
    
    # SUBIR IMÁGENES NUEVAS SI SE ENVÍAN
    if "foto" in update_data:
        if mujer.foto:
            eliminar_imagen_de_cloudinary(mujer.foto)
        update_data["foto"] = subir_imagen_a_cloudinary(update_data["foto"], carpeta="mujeres/fotos")
    
    if "foto_examen" in update_data:
        if mujer.foto_examen:
            eliminar_imagen_de_cloudinary(mujer.foto_examen)
        update_data["foto_examen"] = subir_imagen_a_cloudinary(update_data["foto_examen"], carpeta="mujeres/examenes")
    
    # Aplicar cambios
    for campo, valor in update_data.items():
        setattr(mujer, campo, valor)
    
    db.commit()
    db.refresh(mujer)
    
    # Borrar notificaciones antiguas si cambió la fecha de examen
    if 'fecha_examen' in update_data and fecha_examen_anterior != mujer.fecha_examen:
        deleted = db.query(NotificacionExamenEnviada).filter(
            NotificacionExamenEnviada.mujer_id == mujer_id
        ).delete()
        db.commit()
        print(f"Notificaciones antiguas eliminadas ({deleted}) para {mujer.nombre} al renovar examen")
    
    # === NOTIFICACIÓN EN TIEMPO REAL ===
    bar_del_dueno = db.query(Bar).filter(Bar.dueno_id == mujer.dueno_id).first()
    if bar_del_dueno:
        await notify_bar(
            bar_id=bar_del_dueno.id,
            event_type="mujer_actualizada",
            data={
                "id": mujer.id,
                "nombre": mujer.nombre,
                "foto": mujer.foto,
                "fecha_examen": mujer.fecha_examen.strftime("%d/%m/%Y") if mujer.fecha_examen else None,
                "foto_examen": mujer.foto_examen
            }
        )
    
    return mujer


@router.get("/mujeres/dueno/{dueno_id}", response_model=List[MujerOut])
def obtener_mujeres_por_dueno(dueno_id: int, db: Session = Depends(get_db)):
    mujeres = db.query(Mujer).filter(Mujer.dueno_id == dueno_id).all()
    return mujeres

@router.get("/buscar_usuario/{usuario_id}", response_model=dict)
def obtener_nombre_por_id(usuario_id: int, db: Session = Depends(get_db)):
    dueno = db.query(Dueno).filter(Dueno.id == usuario_id).first()
    if dueno:
        return {"nombre": dueno.nombre, "rol": "dueño"}
    admin = db.query(Administrador).filter(Administrador.id == usuario_id).first()
    if admin:
        return {"nombre": admin.nombre, "rol": "administrador"}
    raise HTTPException(status_code=404, detail="Usuario no encontrado")

@router.get("/administradores/bar/{bar_id}", response_model=List[AdministradorOut])
def obtener_administradores_por_bar(bar_id: int, db: Session = Depends(get_db)):
    admins = db.query(Administrador).filter(Administrador.bar_id == bar_id).all()
    return admins

@router.delete("/administradores/{admin_id}", response_model=dict)
async def eliminar_administrador(admin_id: int, db: Session = Depends(get_db)):  # ← async
    admin = db.query(Administrador).filter(Administrador.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Administrador no encontrado")
    
    bar_id = admin.bar_id  # Guardamos antes de borrar
    
    # Borrar foto de Cloudinary
    if admin.foto:
        eliminar_imagen_de_cloudinary(admin.foto)
    
    db.delete(admin)
    db.commit()

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    if bar_id:
        await notify_bar(
            bar_id=bar_id,
            event_type="administrador_eliminado",
            data={
                "admin_id": admin_id,
                "nombre": admin.nombre
            }
        )
    
    return {"mensaje": "Administrador eliminado correctamente"}

@router.put("/administradores/{admin_id}", response_model=AdministradorOut)
async def actualizar_administrador(admin_id: int, datos: AdministradorUpdate, db: Session = Depends(get_db)):
    admin = db.query(Administrador).filter(Administrador.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Administrador no encontrado")

    bar_id = admin.bar_id

    if datos.nombre is not None and datos.nombre != admin.nombre:
        if db.query(Dueno).filter(Dueno.nombre == datos.nombre).first():
            raise HTTPException(status_code=400, detail="Ese nombre ya pertenece a un dueño")
        admin.nombre = datos.nombre

    if datos.correo is not None and datos.correo != admin.correo:
        if db.query(Administrador).filter(Administrador.correo == datos.correo).filter(Administrador.id != admin_id).first():
            raise HTTPException(status_code=400, detail="Ese correo ya está registrado.")
        admin.correo = datos.correo

    if datos.documento is not None and datos.documento != admin.documento:
        if db.query(Administrador).filter(Administrador.documento == datos.documento).filter(Administrador.id != admin_id).first():
            raise HTTPException(status_code=400, detail="Ese documento ya está registrado.")
        admin.documento = datos.documento

    if datos.telefono is not None:
        admin.telefono = datos.telefono

    if datos.foto is not None:
        if admin.foto:
            eliminar_imagen_de_cloudinary(admin.foto)
        admin.foto = subir_imagen_a_cloudinary(datos.foto, carpeta="administradores")

    if datos.contraseña is not None:
        hashed_password = pwd_context.hash(datos.contraseña)
        admin.contraseña = hashed_password

    print(">>> PERMISOS QUE LLEGAN:",
          "ver=", datos.permiso_ver_productos,
          "inv=", datos.permiso_agregar_inventario,
          "fac=", datos.permiso_generar_facturas,
          "venta=", datos.permiso_venta_1x1)

    if datos.permiso_ver_productos is not None:
        admin.permiso_ver_productos = datos.permiso_ver_productos
    if datos.permiso_agregar_inventario is not None:
        admin.permiso_agregar_inventario = datos.permiso_agregar_inventario
    if datos.permiso_generar_facturas is not None:
        admin.permiso_generar_facturas = datos.permiso_generar_facturas
    if datos.permiso_agregar_personal_femenino is not None:
        admin.permiso_agregar_personal_femenino = datos.permiso_agregar_personal_femenino
    if datos.permiso_venta_1x1 is not None:
        admin.permiso_venta_1x1 = bool(datos.permiso_venta_1x1)

    db.commit()
    db.refresh(admin)
    print(">>> VENTA 1x1 QUEDÓ EN LA BASE:", admin.permiso_venta_1x1)

    if bar_id:
        await notify_bar(
            bar_id=bar_id,
            event_type="administrador_actualizado",
            data={
                "id": admin.id,
                "nombre": admin.nombre,
                "foto": admin.foto,
                "telefono": admin.telefono,
                "correo": admin.correo,
                "permisos": {
                    "ver_productos": admin.permiso_ver_productos,
                    "agregar_inventario": admin.permiso_agregar_inventario,
                    "generar_facturas": admin.permiso_generar_facturas,
                    "agregar_personal_femenino": admin.permiso_agregar_personal_femenino,
                    "venta_1x1": admin.permiso_venta_1x1
                }
            }
        )

    return admin
@router.post("/tareas_crear", response_model=TareaOut)
async def crear_tarea(tarea: TareaCreate, db: Session = Depends(get_db)):  # ← async
    try:
        administrador = db.query(Administrador).filter(
            Administrador.id == tarea.administrador_id
        ).first()
        
        if not administrador:
            raise HTTPException(
                status_code=404, 
                detail=f"Administrador con ID {tarea.administrador_id} no encontrado"
            )
        
        if not administrador.correo:
            raise HTTPException(
                status_code=400,
                detail=f"El administrador {administrador.nombre} no tiene un correo registrado"
            )
        
        bar_nombre = None
        dueno_nombre = None
        
        if administrador.bar_id:
            bar = db.query(Bar).filter(Bar.id == administrador.bar_id).first()
            if bar:
                bar_nombre = bar.nombre
                if bar.dueno_id:
                    dueno = db.query(Dueno).filter(Dueno.id == bar.dueno_id).first()
                    if dueno:
                        dueno_nombre = dueno.nombre
        
        nueva_tarea = Tarea(**tarea.dict())
        db.add(nueva_tarea)
        db.commit()
        db.refresh(nueva_tarea)
        
        enviar_email_tarea(
            destinatario=administrador.correo,
            admin_nombre=administrador.nombre,
            descripcion=tarea.descripcion,
            fecha=tarea.fecha.strftime('%d/%m/%Y'),
            bar_nombre=bar_nombre,
            dueno_nombre=dueno_nombre
        )

        # === NOTIFICACIÓN EN TIEMPO REAL ===
        if administrador.bar_id:
            await notify_bar(
                bar_id=administrador.bar_id,
                event_type="nueva_tarea",
                data={
                    "id": nueva_tarea.id,
                    "descripcion": nueva_tarea.descripcion,
                    "fecha": nueva_tarea.fecha.strftime("%d/%m/%Y"),
                    "estado": nueva_tarea.estado,
                    "administrador_id": administrador.id,
                    "administrador_nombre": administrador.nombre
                }
            )
        
        return nueva_tarea
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error al crear la tarea: {str(e)}"
        )
@router.get("/tareas_ver/{administrador_id}", response_model=List[TareaOut])
def obtener_tareas_por_admin(administrador_id: int, db: Session = Depends(get_db)):
    tareas = db.query(Tarea).filter(Tarea.administrador_id == administrador_id).all()
    return tareas

@router.put("/tareas/{tarea_id}/completar", response_model=TareaOut)
async def completar_tarea(tarea_id: int, db: Session = Depends(get_db)):  # ← async
    tarea = db.query(Tarea).filter(Tarea.id == tarea_id).first()
    if not tarea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"La tarea con el id {tarea_id} no fue encontrada."
        )
    
    # Obtener bar_id a través del administrador
    administrador = db.query(Administrador).filter(Administrador.id == tarea.administrador_id).first()
    bar_id = administrador.bar_id if administrador else None
    
    tarea.estado = "completada"
    tarea.fecha_completada = datetime.now(COLOMBIA_TZ).date()
    db.commit()
    db.refresh(tarea)

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    if bar_id:
        await notify_bar(
            bar_id=bar_id,
            event_type="tarea_completada",
            data={
                "id": tarea.id,
                "descripcion": tarea.descripcion,
                "fecha_completada": tarea.fecha_completada.strftime("%d/%m/%Y"),
                "administrador_id": tarea.administrador_id
            }
        )
    
    return tarea

@router.delete("/tareas_eliminar/{tarea_id}", response_model=dict)
async def eliminar_tarea(tarea_id: int, db: Session = Depends(get_db)):  # ← async
    tarea = db.query(Tarea).filter(Tarea.id == tarea_id).first()
    if not tarea:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    
    # Obtener bar_id antes de borrar
    administrador = db.query(Administrador).filter(Administrador.id == tarea.administrador_id).first()
    bar_id = administrador.bar_id if administrador else None
    
    db.delete(tarea)
    db.commit()

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    if bar_id:
        await notify_bar(
            bar_id=bar_id,
            event_type="tarea_eliminada",
            data={
                "tarea_id": tarea_id,
                "descripcion": tarea.descripcion,
                "estado_anterior": tarea.estado
            }
        )
    
    return {"mensaje": "Tarea eliminada correctamente"}

@router.get("/productos_por_bar/{bar_id}", response_model=List[ProductoOut])
def obtener_productos_por_bar(
    bar_id: int,
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, gt=0, le=100)
):
    productos = db.query(Producto).filter(
        Producto.bar_id == bar_id,
        Producto.estado == 'activo'
    ).offset(skip).limit(limit).all()
    return productos

@router.get("/tareas_pendientes_count/{admin_id}")
async def get_tareas_pendientes_count(admin_id: int, db: Session = Depends(get_db)):
    count = db.query(Tarea).filter(
        Tarea.administrador_id == admin_id,
        Tarea.estado == "pendiente"
    ).count()
    return {"pendientes": count}

@router.post("/crear_productos", response_model=ProductoOut)
async def crear_producto(producto: ProductoCreate, db: Session = Depends(get_db)):  # ← async
    # USAR CARPETA ESPECÍFICA DEL BAR
    imagen_url = subir_imagen_a_cloudinary(
        producto.imagen, 
        carpeta="productos",
        bar_id=producto.bar_id
    )
    
    nuevo_producto = Producto(
        nombre=producto.nombre,
        imagen=imagen_url,
        cantidad=producto.cantidad,
        precio=producto.precio,
        bar_id=producto.bar_id,
        estado='activo'
    )
    
    db.add(nuevo_producto)
    db.commit()
    db.refresh(nuevo_producto)
    
    mensaje_historial = f"Se agregó correctamente el producto: {nuevo_producto.nombre}."
    tipo_historial = "agrego"
    agregar_a_historial(
        db=db,
        bar_id=nuevo_producto.bar_id,
        producto_id=nuevo_producto.id,
        mensaje=mensaje_historial,
        tipo=tipo_historial
    )
    db.commit()

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=producto.bar_id,
        event_type="producto_creado",
        data={
            "id": nuevo_producto.id,
            "nombre": nuevo_producto.nombre,
            "imagen": nuevo_producto.imagen,
            "cantidad": nuevo_producto.cantidad,
            "precio": float(nuevo_producto.precio)
        }
    )
    
    return nuevo_producto

@router.delete("/eliminar_producto/{producto_id}")
async def eliminar_producto_logico(producto_id: int, db: Session = Depends(get_db)):  # ← async
    producto_a_eliminar = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto_a_eliminar:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Producto no encontrado.")
    
    bar_id = producto_a_eliminar.bar_id  # Guardamos antes de cambiar estado
    
    # Borrar imagen de Cloudinary
    if producto_a_eliminar.imagen:
        eliminar_imagen_de_cloudinary(producto_a_eliminar.imagen)
    
    # Marcar como eliminado
    producto_a_eliminar.estado = 'eliminado'
    db.commit()
    db.refresh(producto_a_eliminar)
    
    # Registrar en historial
    mensaje_historial = f"Se eliminó el producto: {producto_a_eliminar.nombre}."
    tipo_historial = "elimino"
    agregar_a_historial(
        db=db,
        bar_id=bar_id,
        producto_id=producto_a_eliminar.id,
        mensaje=mensaje_historial,
        tipo=tipo_historial
    )
    db.commit()

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=bar_id,
        event_type="producto_eliminado",
        data={
            "id": producto_a_eliminar.id,
            "nombre": producto_a_eliminar.nombre
        }
    )
    
    return {"mensaje": f"Producto '{producto_a_eliminar.nombre}' marcado como eliminado y su imagen borrada de la nube."}

from fastapi import HTTPException, status
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def agregar_a_historial(
    db: Session,
    bar_id: int,
    producto_id: int,
    mensaje: str,
    tipo: str
):
    logger.info("ENTRAMOS A agregar_a_historial !!!")
    logger.info(f"bar_id: {bar_id}, producto_id: {producto_id}")
    logger.info(f"mensaje: {mensaje}")
    logger.info(f"tipo: {tipo}")

    nuevo = Historial(
        bar_id=bar_id,
        producto_id=producto_id,
        mensaje=mensaje,
        tipo=tipo,
        tiempo=datetime.now(COLOMBIA_TZ)  # ← CORREGIDO: ahora usa hora de Bogotá
    )
    db.add(nuevo)
    logger.info("Historial agregado a la sesión con db.add()")
    logger.info(f"ID del nuevo historial (aún sin commit): {nuevo.id}")
@router.put("/editar_producto/{producto_id}", response_model=ProductoOut)
async def editar_producto(producto_id: int, producto_data: ProductoUpdate, db: Session = Depends(get_db)):  # ← async
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    bar_id = producto.bar_id  # Guardamos para notificar
    
    update_data = producto_data.dict(exclude_unset=True)
    
    # SUBIR NUEVA IMAGEN
    if "imagen" in update_data:
        if producto.imagen:
            eliminar_imagen_de_cloudinary(producto.imagen)
        update_data["imagen"] = subir_imagen_a_cloudinary(
            update_data["imagen"], 
            carpeta="productos",
            bar_id=bar_id
        )
    
    for campo, valor in update_data.items():
        setattr(producto, campo, valor)
    
    db.commit()
    db.refresh(producto)

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=bar_id,
        event_type="producto_actualizado",
        data={
            "id": producto.id,
            "nombre": producto.nombre,
            "imagen": producto.imagen,
            "cantidad": producto.cantidad,
            "precio": float(producto.precio)
        }
    )
    
    return producto
@router.patch("/actualizar_productos/{producto_id}")
@router.put("/actualizar_productos/{producto_id}")
async def actualizar_producto(  # ← async
    producto_id: int,
    producto_update: schemas.ProductoUpdate,
    db: Session = Depends(get_db)
):
    producto_db = db.query(modelos.Producto).filter(modelos.Producto.id == producto_id).first()
    if not producto_db:
        raise HTTPException(status_code=404, detail=f"Producto con ID {producto_id} no encontrado.")
    
    bar_id = producto_db.bar_id  # Guardamos para notificar
    
    update_data = producto_update.dict(exclude_unset=True)
    
    # DETECCIÓN Y REGISTRO DEL CAMBIO DE STOCK
    if "cantidad" in update_data:
        nueva = update_data["cantidad"]
        anterior = producto_db.cantidad
        diferencia = nueva - anterior
        
        if diferencia > 0:
            mensaje = f"➕ Aumentó {producto_db.nombre}: +{diferencia} und"
            tipo = "aumento"
        elif diferencia < 0:
            mensaje = f"➖ Disminuyó {producto_db.nombre}: -{abs(diferencia)} und"
            tipo = "disminuyo"
        else:
            mensaje = f"✏️ Ajuste en {producto_db.nombre} (sin cambio)"
            tipo = "ajuste"
        
        agregar_a_historial(
            db=db,
            bar_id=bar_id,
            producto_id=producto_db.id,
            mensaje=mensaje,
            tipo=tipo
        )
    
    # SUBIR NUEVA IMAGEN
    if "imagen" in update_data:
        if producto_db.imagen:
            eliminar_imagen_de_cloudinary(producto_db.imagen)
        update_data["imagen"] = subir_imagen_a_cloudinary(
            update_data["imagen"], 
            carpeta="productos",
            bar_id=bar_id
        )
    
    for key, value in update_data.items():
        setattr(producto_db, key, value)
    
    db.commit()
    db.refresh(producto_db)

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=bar_id,
        event_type="producto_actualizado",
        data={
            "id": producto_db.id,
            "nombre": producto_db.nombre,
            "imagen": producto_db.imagen,
            "cantidad": producto_db.cantidad,
            "precio": float(producto_db.precio)
        }
    )
    
    return producto_db
@router.get("/historial/bar/{bar_id}", response_model=List[HistorialSimpleOut])
def obtener_historial_por_bar(
    bar_id: int, 
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100)
):
    historial_query = db.query(Historial).filter(Historial.bar_id == bar_id)
    historial_paginado = historial_query.order_by(desc(Historial.tiempo)).offset(skip).limit(limit).all()

    if not historial_paginado:
        return []

    return historial_paginado

@router.get("/productos_por_bar2/{bar_id}", response_model=List[schemas.ProductoOut])
def get_productos_para_facturar(bar_id: int, db: Session = Depends(get_db)):
    productos = db.query(modelos.Producto).filter(
        modelos.Producto.bar_id == bar_id,
        modelos.Producto.cantidad > 0,
        modelos.Producto.estado == 'activo'
    ).all()
    
    if not productos:
        return []
    
    return productos
@router.post("/generar_factura", response_model=schemas.FacturaOut, status_code=status.HTTP_201_CREATED)
async def generar_factura(factura_data: schemas.FacturaCreateRequest, db: Session = Depends(get_db)):  # ← async
    db_bar = db.query(modelos.Bar).filter(modelos.Bar.id == factura_data.bar_id).first()
    db_admin = db.query(modelos.Administrador).filter(modelos.Administrador.id == factura_data.administrador_id).first()
    if not db_bar or not db_admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bar o administrador no encontrado")
    
    total_ingresos = 0.0
    detalles_factura_modelos = []
    detalles_para_email = []
    
    for item in factura_data.productos:
        db_producto = db.query(modelos.Producto).filter(modelos.Producto.id == item.producto_id).first()
        if not db_producto:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Producto con ID {item.producto_id} no encontrado")
        
        if item.cantidad_final < 0 or item.cantidad_final > db_producto.cantidad:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cantidad final para el producto '{db_producto.nombre}' es inválida."
            )
        
        cantidad_vendida = db_producto.cantidad - item.cantidad_final
        subtotal = cantidad_vendida * db_producto.precio
        cantidad_inicial_producto = db_producto.cantidad
        
        # Actualizar stock del producto
        db_producto.cantidad = item.cantidad_final
        db.add(db_producto)
        
        detalle = modelos.DetalleFactura(
            producto_id=db_producto.id,
            nombre_producto=db_producto.nombre,
            precio_unitario=db_producto.precio,
            cantidad_inicial=cantidad_inicial_producto,
            cantidad_final=item.cantidad_final,
            cantidad_vendida=cantidad_vendida,
            subtotal=subtotal
        )
        detalles_factura_modelos.append(detalle)
        
        total_ingresos += subtotal
        
        detalles_para_email.append(schemas.DetalleFacturaOut(
            id=0,
            producto_id=db_producto.id,
            nombre_producto=db_producto.nombre,
            imagen_producto=db_producto.imagen,
            cantidad_inicial=cantidad_inicial_producto,
            cantidad_final=item.cantidad_final,
            cantidad_vendida=cantidad_vendida,
            precio_unitario=db_producto.precio,
            subtotal=subtotal
        ))
    
    total_gastos = 0.0
    gastos_modelos = []
    gastos_para_email = []
    
    if factura_data.gastos_hormiga:
        for gasto_in in factura_data.gastos_hormiga:
            total_gastos += gasto_in.precio
            gasto_modelo = modelos.Gasto(
                nombre=gasto_in.nombre,
                precio=gasto_in.precio
            )
            gastos_modelos.append(gasto_modelo)
            gastos_para_email.append(schemas.GastoOut(
                id=0, nombre=gasto_in.nombre, precio=gasto_in.precio
            ))
    
    total_neto = total_ingresos - total_gastos
    now_colombia = datetime.now(COLOMBIA_TZ)

    nueva_factura = modelos.Factura(
        bar_id=factura_data.bar_id,
        administrador_id=factura_data.administrador_id,
        total_ingresos=total_ingresos,
        total_gastos=total_gastos,
        total_neto=total_neto,
        detalles_factura=detalles_factura_modelos,
        gastos=gastos_modelos,
        fecha=now_colombia.date(),
        hora=now_colombia
    )
    
    db.add(nueva_factura)
    db.commit()
    db.refresh(nueva_factura)
    
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == db_bar.dueno_id).first()
    if not db_dueno:
        print("Advertencia: Dueño del bar no encontrado. No se puede enviar el correo.")
        # Seguimos aunque no haya dueño (la factura ya se creó)
    
    hora_colombia = nueva_factura.hora.replace(tzinfo=COLOMBIA_TZ)
    fecha_formateada = nueva_factura.fecha.strftime("%d/%m/%Y")
    hora_formateada = hora_colombia.strftime("%I:%M %p")
    invoice_data_for_email = schemas.FacturaData(
        id=nueva_factura.id,
        fecha=fecha_formateada,
        hora=hora_formateada,
        admin_nombre=db_admin.nombre,
        total_ingresos=nueva_factura.total_ingresos,
        total_gastos=nueva_factura.total_gastos, 
        total_neto=nueva_factura.total_neto, 
        detalles=detalles_para_email,
        gastos=gastos_para_email, 
        bar_nombre=db_bar.nombre
    )
    
    html_content = schemas.generate_invoice_html(invoice_data_for_email)
    asunto_correo = f"Factura del bar '{db_bar.nombre}' - {fecha_formateada} {hora_formateada}"
    
    try:
        send_email(db_dueno.correo, asunto_correo, html_content)
    except Exception as e:
        print(f"Error al enviar el correo: {e}")

    # === NOTIFICACIÓN EN TIEMPO REAL (LO MÁS IMPORTANTE) ===
    await notify_bar(
        bar_id=factura_data.bar_id,
        event_type="nueva_factura",
        data={
            "id": nueva_factura.id,
            "fecha": fecha_formateada,
            "hora": hora_formateada,
            "total_ingresos": float(nueva_factura.total_ingresos),
            "total_gastos": float(nueva_factura.total_gastos),
            "total_neto": float(nueva_factura.total_neto),
            "admin_nombre": db_admin.nombre,
            "admin_foto": db_admin.foto
        }
    )
    
    return nueva_factura

@router.get("/facturas/{factura_id}/admin/{administrador_id}", response_model=schemas.FacturaOut)
def get_factura_by_admin(factura_id: int, administrador_id: int, db: Session = Depends(get_db)):
    db_factura = db.query(modelos.Factura).filter(modelos.Factura.id == factura_id).first()
    if not db_factura:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factura no encontrada")
    if db_factura.administrador_id != administrador_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes permiso para ver esta factura")
    return db_factura

@router.get("/facturas/administrador/{administrador_id}/bar/{bar_id}", response_model=List[schemas.FacturaOut])
def get_facturas_by_admin_and_bar(
    administrador_id: int,
    bar_id: int,
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 10
):
    facturas_query = db.query(modelos.Factura).options(
        joinedload(modelos.Factura.detalles_factura).joinedload(modelos.DetalleFactura.producto),
        joinedload(modelos.Factura.gastos)
    ).filter(
        modelos.Factura.administrador_id == administrador_id,
        modelos.Factura.bar_id == bar_id
    ).order_by(modelos.Factura.fecha.desc(), modelos.Factura.hora.desc())

    facturas = facturas_query.offset(skip).limit(limit).all()
    if not facturas:
        return []

    facturas_con_info = []
    for factura in facturas:
        detalles = []
        for detalle in factura.detalles_factura:
            detalle_dict = {
                "id": detalle.id,
                "producto_id": detalle.producto_id,
                "nombre_producto": detalle.nombre_producto,
                "precio_unitario": detalle.precio_unitario,
                "cantidad_inicial": detalle.cantidad_inicial,
                "cantidad_final": detalle.cantidad_final,
                "cantidad_vendida": detalle.cantidad_vendida,
                "subtotal": detalle.subtotal,
                "imagen_producto": detalle.producto.imagen if detalle.producto else None
            }
            detalles.append(detalle_dict)
        
        gastos = [
            {"id": gasto.id, "nombre": gasto.nombre, "precio": gasto.precio}
            for gasto in factura.gastos
        ]

        factura_dict = {
            "id": factura.id,
            "fecha": factura.fecha,
            "hora": factura.hora,
            "administrador_id": factura.administrador_id,
            "bar_id": factura.bar_id,
            "total_ingresos": factura.total_ingresos,
            "total_gastos": factura.total_gastos,
            "total_neto": factura.total_neto,
            "detalles_factura": detalles,
            "gastos": gastos,
            "admin_nombre": factura.administrador_rel.nombre,
            "admin_foto": factura.administrador_rel.foto
        }
        facturas_con_info.append(factura_dict)

    return facturas_con_info
@router.post("/administradores", response_model=AdministradorOut)
async def crear_administrador(admin: AdministradorCreate, db: Session = Depends(get_db)): # ← async
    if db.query(Dueno).filter(Dueno.nombre == admin.nombre).first():
        raise HTTPException(status_code=400, detail="Ese nombre ya pertenece a un dueño")
    if db.query(Administrador).filter(Administrador.correo == admin.correo).first():
        raise HTTPException(status_code=400, detail="Ya existe un administrador con ese correo electrónico.")
  
    if db.query(Administrador).filter(Administrador.documento == admin.documento).first():
        raise HTTPException(status_code=400, detail="Ya existe un administrador con ese documento.")
  
    max_id_dueno = db.query(func.max(Dueno.id)).scalar() or 0
    max_id_admin = db.query(func.max(Administrador.id)).scalar() or 0
    nuevo_id = max(max_id_dueno, max_id_admin) + 1
    hashed_password = pwd_context.hash(admin.contraseña)
    foto_url = subir_imagen_a_cloudinary(admin.foto, carpeta="administradores")
    nuevo_admin = Administrador(
        id=nuevo_id,
        nombre=admin.nombre,
        correo=admin.correo,
        documento=admin.documento,
        foto=foto_url,
        telefono=admin.telefono,
        contraseña=hashed_password,
        bar_id=admin.bar_id,
        # ASIGNAR PERMISOS (usa valores del request o defaults)
        permiso_ver_productos=admin.permiso_ver_productos,
        permiso_agregar_inventario=admin.permiso_agregar_inventario,
        permiso_generar_facturas=admin.permiso_generar_facturas,
        permiso_agregar_personal_femenino=admin.permiso_agregar_personal_femenino,
        permiso_venta_1x1=admin.permiso_venta_1x1
    )
    db.add(nuevo_admin)
    db.commit()
    db.refresh(nuevo_admin)
    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=admin.bar_id,
        event_type="administrador_creado",
        data={
            "id": nuevo_admin.id,
            "nombre": nuevo_admin.nombre,
            "foto": nuevo_admin.foto,
            "telefono": nuevo_admin.telefono,
            "correo": nuevo_admin.correo,
            # Incluir permisos en la notificación si es necesario
            "permisos": {
                "ver_productos": nuevo_admin.permiso_ver_productos,
                "agregar_inventario": nuevo_admin.permiso_agregar_inventario,
                "generar_facturas": nuevo_admin.permiso_generar_facturas,
                "agregar_personal_femenino": nuevo_admin.permiso_agregar_personal_femenino,
                "venta_1x1": nuevo_admin.permiso_venta_1x1
            }
        }
    )
    return nuevo_admin
@router.get("/bar_tipo/{bar_id}", response_model=BarOut)
async def obtener_bar(bar_id: int, db: Session = Depends(get_db)):
    """
    Obtiene la información completa de un bar por su ID
    """
    bar = db.query(Bar).filter(Bar.id == bar_id).first()
    if not bar:
        raise HTTPException(status_code=404, detail="Bar no encontrado")
    return bar

@router.get("/facturas/bar/{bar_id}", response_model=List[schemas.FacturaOut])
def get_facturas_by_bar(
    bar_id: int, 
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(15, ge=1, le=100)
):
    """
    Obtiene facturas de un bar con paginación para implementar scroll infinito.
    """
    facturas = db.query(modelos.Factura).options(
        joinedload(modelos.Factura.detalles_factura).joinedload(modelos.DetalleFactura.producto),
        joinedload(modelos.Factura.administrador_rel),
        joinedload(modelos.Factura.gastos)
    ).filter(
        modelos.Factura.bar_id == bar_id
    ).order_by(modelos.Factura.fecha.desc(), modelos.Factura.hora.desc()).offset(skip).limit(limit).all()
    
    if not facturas:
        return []
    
    facturas_con_info = []
    for factura in facturas:
        detalles = []
        for detalle in factura.detalles_factura:
            detalle_dict = {
                "id": detalle.id,
                "producto_id": detalle.producto_id,
                "nombre_producto": detalle.nombre_producto,
                "precio_unitario": detalle.precio_unitario,
                "cantidad_inicial": detalle.cantidad_inicial,
                "cantidad_final": detalle.cantidad_final,
                "cantidad_vendida": detalle.cantidad_vendida,
                "subtotal": detalle.subtotal,
                "imagen_producto": detalle.producto.imagen if detalle.producto else None
            }
            detalles.append(detalle_dict)
        
        gastos = [
            {"id": gasto.id, "nombre": gasto.nombre, "precio": gasto.precio}
            for gasto in factura.gastos
        ]

        factura_dict = {
            "id": factura.id,
            "fecha": factura.fecha,
            "hora": factura.hora,
            "administrador_id": factura.administrador_id,
            "bar_id": factura.bar_id,
            "total_ingresos": factura.total_ingresos,
            "total_gastos": factura.total_gastos,
            "total_neto": factura.total_neto,
            "detalles_factura": detalles,
            "gastos": gastos,
            "admin_nombre": factura.administrador_rel.nombre if factura.administrador_rel else "Desconocido",
            "admin_foto": factura.administrador_rel.foto if factura.administrador_rel else None
        }
        facturas_con_info.append(factura_dict)

    return facturas_con_info
@router.get("/verificar_dueno", response_model=Dict[str, bool])
def verificar_existencia_dueno(db: Session = Depends(get_db)):
    """
    Verifica si existe al menos un dueño en la base de datos.
    """
    dueno = db.query(Dueno).first()
    return {"existe_dueno": bool(dueno)}

@router.put("/dueno/{dueno_id}", response_model=schemas.DuenoOut)
async def update_dueno_data(  # ← async
    dueno_id: int, 
    dueno_update: schemas.DuenoUpdate, 
    db: Session = Depends(get_db)
):
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == dueno_id).first()
    if not db_dueno:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dueño no encontrado")

    update_data = dueno_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        if key in ["nombre", "telefono", "correo"]:
            setattr(db_dueno, key, value)
    
    db.commit()
    db.refresh(db_dueno)

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    # Notificamos a TODOS los bares del dueño
    bares_del_dueno = db.query(Bar).filter(Bar.dueno_id == dueno_id).all()
    for bar in bares_del_dueno:
        await notify_bar(
            bar_id=bar.id,
            event_type="dueno_actualizado",
            data={
                "dueno_id": db_dueno.id,
                "nombre": db_dueno.nombre,
                "telefono": db_dueno.telefono,
                "correo": db_dueno.correo,
                "imagen": db_dueno.imagen
            }
        )

    return db_dueno
@router.put("/dueno/{dueno_id}/password")
def update_dueno_password(
    dueno_id: int,
    password_data: schemas.PasswordUpdate,
    db: Session = Depends(get_db)
):
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == dueno_id).first()
    if not db_dueno:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dueño no encontrado")
    
    hashed_password = pwd_context.hash(password_data.new_password)
    db_dueno.contraseña = hashed_password
    db.commit()
    return {"message": "Contraseña actualizada exitosamente"}

@router.put("/dueno/{dueno_id}/photo")
async def update_dueno_photo(  # ← async
    dueno_id: int,
    photo_data: schemas.PhotoUpdate,
    db: Session = Depends(get_db)
):
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == dueno_id).first()
    if not db_dueno:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dueño no encontrado")
    
    # Eliminar imagen anterior
    if db_dueno.imagen:
        eliminar_imagen_de_cloudinary(db_dueno.imagen)
    
    # Subir nueva imagen
    foto_url = subir_imagen_a_cloudinary(photo_data.photo_url, carpeta="duenos")
    db_dueno.imagen = foto_url
    
    db.commit()
    db.refresh(db_dueno)

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    # Notificamos a todos los bares del dueño
    bares_del_dueno = db.query(Bar).filter(Bar.dueno_id == dueno_id).all()
    for bar in bares_del_dueno:
        await notify_bar(
            bar_id=bar.id,
            event_type="dueno_foto_actualizada",
            data={
                "dueno_id": db_dueno.id,
                "imagen": db_dueno.imagen
            }
        )
    
    return {"message": "Imagen de perfil actualizada exitosamente", "photoUrl": db_dueno.imagen}
def send_email(to_email: str, subject: str, html_content: str):
    """Envía un correo electrónico con contenido HTML."""
    try:
        email_user = os.getenv("EMAIL_USER")
        email_pass = os.getenv("EMAIL_PASS")
        email_host = os.getenv("EMAIL_HOST")
        email_port = int(os.getenv("EMAIL_PORT"))

        if not email_user or not email_pass:
            print("Error: Las credenciales de correo no están configuradas en las variables de entorno.")
            return

        msg = MIMEMultipart()
        msg['From'] = email_user
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(html_content, 'html'))

        with smtplib.SMTP(email_host, email_port) as server:
            server.starttls()
            server.login(email_user, email_pass)
            server.sendmail(email_user, to_email, msg.as_string())
        
        print(f"Correo enviado exitosamente a {to_email}")
        
    except Exception as e:
        print(f"Error al enviar el correo: {e}")

@router.post("/dueno/{dueno_id}/verify-password")
def verify_dueno_password(
    dueno_id: int,
    password_data: schemas.PasswordCheck,
    db: Session = Depends(get_db)
):
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == dueno_id).first()
    if not db_dueno:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dueño no encontrado")
    if not pwd_context.verify(password_data.password, db_dueno.contraseña):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Contraseña incorrecta")
    return {"message": "Contraseña verificada exitosamente"}

@router.post("/historial/bar/{bar_id}/eliminar-y-enviar-email", status_code=status.HTTP_200_OK)
async def delete_history_and_send_email_endpoint(bar_id: int, db: Session = Depends(get_db)):
    history_to_delete = db.query(modelos.Historial).filter(modelos.Historial.bar_id == bar_id).all()
    
    bar = db.query(modelos.Bar).filter(modelos.Bar.id == bar_id).first()
    if not bar:
        raise HTTPException(status_code=404, detail="Bar no encontrado")
        
    dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == bar.dueno_id).first()
    if not dueno:
        raise HTTPException(status_code=404, detail="Dueño del bar no encontrado")

    history_data_for_email = schemas.HistorialEmailData(
        bar_nombre=bar.nombre,
        fecha_borrado=datetime.now(COLOMBIA_TZ).strftime('%d/%m/%Y %H:%M:%S'),
        historial=[schemas.HistorialEmailItem.from_orm(item) for item in history_to_delete]
    )
    
    html_content = schemas.generate_history_html(history_data_for_email)
    send_email(to_email=dueno.correo, subject=f"Copia de seguridad del Historial de {bar.nombre}", html_content=html_content)

    db.query(modelos.Historial).filter(modelos.Historial.bar_id == bar_id).delete(synchronize_session=False)
    db.commit()

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=bar_id,
        event_type="historial_eliminado",
        data={
            "bar_id": bar_id,
            "bar_nombre": bar.nombre,
            "mensaje": "El historial de movimientos ha sido limpiado y enviado por correo al dueño."
        }
    )

    return {"message": "Historial eliminado y copia enviada al correo del dueño."}
@router.post("/dueno/forgot-password")
def forgot_password(request: schemas.ForgotPasswordRequest, db: Session = Depends(get_db)):
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.correo == request.correo).first()
    if not db_dueno:
        return {"message": "Si el correo está registrado, recibirás un código para restablecer tu contraseña."}

    reset_code = f"{secrets.randbelow(1000000):06d}"
    expires_at = datetime.now(COLOMBIA_TZ) + timedelta(minutes=15)  # ← CORREGIDO

    db.query(modelos.PasswordResetToken).filter(modelos.PasswordResetToken.dueno_id == db_dueno.id).delete()
    db.commit()

    new_token = modelos.PasswordResetToken(
        token=reset_code,
        dueno_id=db_dueno.id,
        expires_at=expires_at
    )
    db.add(new_token)
    db.commit()
    db.refresh(new_token)

    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Recuperación de Contraseña</title>
        <style>
            body {{ font-family: sans-serif; background-color: #f4f4f4; color: #333; margin: 0; padding: 0; }}
            .container {{ max-width: 600px; margin: 20px auto; background-color: #ffffff; border-radius: 10px; overflow: hidden; box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1); }}
            .header {{ background-color: #000000; color: #ffffff; padding: 20px; text-align: center; }}
            .content {{ padding: 30px; text-align: center; color: #000000; }}
            .code-box {{ background-color: #ff69b4; color: #ffffff; padding: 15px 30px; margin: 25px 0; font-size: 32px; font-weight: bold; border-radius: 8px; display: inline-block; letter-spacing: 5px; }}
            .footer {{ background-color: #000000; color: #ffffff; padding: 20px; text-align: center; font-size: 12px; }}
            h2 {{ color: #ff69b4; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Recuperación de Contraseña</h1>
            </div>
            <div class="content">
                <h2>Hola {db_dueno.nombre},</h2>
                <p>Hemos recibido una solicitud para restablecer tu contraseña. Usa el siguiente código numérico:</p>
                <div class="code-box">{reset_code}</div>
                <p>Este código es válido por 15 minutos. Si no solicitaste este cambio, por favor ignora este correo.</p>
            </div>
            <div class="footer">
                <p>Control AS. Todos los derechos reservados.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    try:
        send_email(to_email=db_dueno.correo, subject="Recuperación de Contraseña", html_content=html_content)
    except Exception as e:
        print(f"Error al enviar el correo: {e}")

    return {"message": "Si el correo está registrado, recibirás un código para restablecer tu contraseña."}

@router.post("/dueno/reset-password")
def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    db_token = db.query(modelos.PasswordResetToken).filter(modelos.PasswordResetToken.token == request.token).first()
    if not db_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Código inválido.")
    if db_token.expires_at < datetime.now(COLOMBIA_TZ):  # ← CORREGIDO
        db.delete(db_token)
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El código ha expirado.")

    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == db_token.dueno_id).first()
    if not db_dueno:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dueño no encontrado.")

    hashed_password = pwd_context.hash(request.nueva_contraseña)
    db_dueno.contraseña = hashed_password
    db.commit()
    db.delete(db_token)
    db.commit()

    return {"message": "Contraseña actualizada exitosamente."}

@router.delete("/bares/{bar_id}/facturas")
async def delete_all_bar_invoices(bar_id: int, db: Session = Depends(get_db)):  # ← async
    bar = db.query(Bar).filter(Bar.id == bar_id).first()
    if not bar:
        raise HTTPException(status_code=404, detail=f"Bar con ID {bar_id} no encontrado.")

    db.query(DetalleFactura).filter(
        DetalleFactura.factura_id.in_(
            db.query(Factura.id).filter(Factura.bar_id == bar_id)
        )
    ).delete(synchronize_session=False)

    db.query(Gasto).filter(
        Gasto.factura_id.in_(
            db.query(Factura.id).filter(Factura.bar_id == bar_id)
        )
    ).delete(synchronize_session=False)

    db.query(Factura).filter(Factura.bar_id == bar_id).delete(synchronize_session=False)

    db.query(Producto).filter(
        Producto.bar_id == bar_id,
        Producto.estado == "eliminado"
    ).delete(synchronize_session=False)

    db.query(ProductoEliminado).filter(ProductoEliminado.bar_id == bar_id).delete(synchronize_session=False)

    db.commit()

    # === NOTIFICACIÓN EN TIEMPO REAL ===
    await notify_bar(
        bar_id=bar_id,
        event_type="limpieza_masiva_completada",
        data={
            "bar_id": bar_id,
            "mensaje": "Se ha realizado una limpieza completa: todas las facturas y productos eliminados han sido borrados permanentemente."
        }
    )

    return {
        "mensaje": "Limpieza completa realizada: facturas, detalles, gastos, productos eliminados y backup borrados."
    }

from dateutil.relativedelta import relativedelta

def chequear_y_notificar_examenes_vencidos():
    db = next(get_db())
    hoy = datetime.now(COLOMBIA_TZ).date()  # ← CORREGIDO: era date.today()
    
    try:
        fecha_limite = hoy - relativedelta(months=6)
        mujeres_vencidas = db.query(Mujer).filter(
            Mujer.fecha_examen.is_not(None),
            Mujer.fecha_examen < fecha_limite
        ).all()

        for mujer in mujeres_vencidas:
            ya_notificado = db.query(NotificacionExamenEnviada).filter(
                NotificacionExamenEnviada.mujer_id == mujer.id,
                NotificacionExamenEnviada.fecha_vencimiento_notificada == mujer.fecha_examen
            ).first()

            if ya_notificado:
                continue

            dueno = db.query(Dueno).filter(Dueno.id == mujer.dueno_id).first()
            if not dueno or not dueno.correo:
                continue

            fecha_vencimiento = mujer.fecha_examen + relativedelta(months=6)
            dias_vencido = (hoy - fecha_vencimiento).days

            subject = f"URGENTE: Examen médico VENCIDO - {mujer.nombre} ({dias_vencido} días)"
            
            html = f"""
            <!DOCTYPE html>
            <html lang="es">
            <head>
                <meta charset="utf-8">
                <title>¡ALERTA! Examen Médico Vencido</title>
                <style>
                    body {{ margin: 0; padding: 0; background: #f4f4f4; font-family: 'Segoe UI', Arial, sans-serif; }}
                    .container {{ max-width: 650px; margin: 20px auto; background: white; border-radius: 20px; overflow: hidden; box-shadow: 0 15px 40px rgba(0,0,0,0.2); }}
                    .header {{ background: linear-gradient(135deg, #e74c3c, #c0392b); padding: 35px 20px; text-align: center; color: white; }}
                    .header h1 {{ margin: 0; font-size: 32px; font-weight: bold; }}
                    .alert-icon {{ font-size: 60px; margin-bottom: 10px; }}
                    .body {{ padding: 40px 30px; color: #333; line-height: 1.7; }}
                    .warning-box {{ background: #ffebee; border-left: 8px solid #e74c3c; padding: 20px; margin: 25px 0; border-radius: 8px; }}
                    .mujer-name {{ font-size: 28px; color: #e74c3c; font-weight: bold; margin: 20px 0; text-align: center; }}
                    .info-table {{ width: 100%; border-collapse: collapse; margin: 25px 0; }}
                    .info-table td {{ padding: 12px 15px; border-bottom: 1px solid #eee; }}
                    .label {{ font-weight: bold; color: #e74c3c; width: 40%; }}
                    .value {{ color: #222; }}
                    .urgent {{ color: #e74c3c; font-weight: bold; font-size: 18px; }}
                    .footer {{ background: #222; color: #aaa; padding: 25px; text-align: center; font-size: 13px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <div class="alert-icon">⚠️</div>
                        <h1>¡ALERTA!</h1>
                        <p style="margin:5px 0 0; font-size:18px;">Examen Médico VENCIDO</p>
                    </div>

                    <div class="body">
                        <p><strong>Hola {dueno.nombre}</strong>,</p>
                        
                        <div class="warning-box">
                            <p class="urgent">La siguiente trabajadora tiene su examen médico <strong>VENCIDO:</strong></p>
                        </div>

                        <h2 class="mujer-name">💃 {mujer.nombre.upper()}</h2>

                        <table class="info-table">
                            <tr>
                                <td class="label">Documento:</td>
                                <td class="value"><strong>{mujer.documento or 'No registrado'}</strong></td>
                            </tr>
                            <tr>
                                <td class="label">Teléfono:</td>
                                <td class="value"><strong>{mujer.telefono or 'No registrado'}</strong></td>
                            </tr>
                            <tr>
                                <td class="label">Último examen:</td>
                                <td class="value">{mujer.fecha_examen.strftime('%d/%m/%Y')}</td>
                            </tr>
                            <tr>
                                <td class="label">Venció el:</td>
                                <td class="value urgent">{fecha_vencimiento.strftime('%d/%m/%Y')}</td>
                            </tr>
                            <tr>
                                <td class="label">Días vencido:</td>
                                <td class="value urgent"><strong>{dias_vencido} día{'s' if dias_vencido != 1 else ''}</strong></td>
                            </tr>
                        </table>

                        <p style="text-align:center; font-size:18px; color:#e74c3c;">
                            Es importante renovar el examen médico cada 6 meses.
                        </p>
                    </div>

                    <div class="footer">
                        <p>Control AS © 2025 • Sistema de Gestión • Notificación Automática</p>
                    </div>
                </div>
            </body>
            </html>
            """

            send_email(dueno.correo, subject, html)
            db.add(NotificacionExamenEnviada(
                mujer_id=mujer.id,
                fecha_vencimiento_notificada=mujer.fecha_examen
            ))
            db.commit()
            print(f"[ALERTA] Correo CRÍTICO enviado → {mujer.nombre} | {dias_vencido} días vencida")

    except Exception as e:
        db.rollback()
        print(f"Error crítico en notificaciones: {e}")
    finally:
        db.close()

def limpiar_facturas_y_productos_eliminados_mensual():
    db: Session = next(get_db())
    try:
        bares = db.query(modelos.Bar).all()
        
        for bar in bares:
            db.query(modelos.DetalleFactura).filter(
                modelos.DetalleFactura.factura_id.in_(
                    db.query(modelos.Factura.id).filter(modelos.Factura.bar_id == bar.id)
                )
            ).delete(synchronize_session=False)

            db.query(modelos.Gasto).filter(
                modelos.Gasto.factura_id.in_(
                    db.query(modelos.Factura.id).filter(modelos.Factura.bar_id == bar.id)
                )
            ).delete(synchronize_session=False)

            db.query(modelos.Factura).filter(modelos.Factura.bar_id == bar.id).delete(synchronize_session=False)

            db.query(modelos.Producto).filter(
                modelos.Producto.bar_id == bar.id,
                modelos.Producto.estado == "eliminado"
            ).delete(synchronize_session=False)

            db.query(modelos.ProductoEliminado).filter(modelos.ProductoEliminado.bar_id == bar.id).delete(synchronize_session=False)

            db.commit()
            print(f"[{datetime.now(COLOMBIA_TZ)}] Limpieza mensual automática completada → {bar.nombre} (ID: {bar.id})")  # ← CORREGIDO

    except Exception as e:
        db.rollback()
        print(f"ERROR en limpieza mensual automática: {e}")
    finally:
        db.close()

def limpiar_tareas_completadas_mensual():
    db: Session = next(get_db())
    try:
        tareas_completadas = db.query(modelos.Tarea).options(
            joinedload(modelos.Tarea.administrador)
            .joinedload(modelos.Administrador.bar)
            .joinedload(modelos.Bar.dueno)
        ).filter(
            modelos.Tarea.estado == "completada"
        ).all()

        if not tareas_completadas:
            print(f"[{datetime.now(COLOMBIA_TZ)}] No hay tareas completadas. Nada que enviar ni borrar.")  # ← CORREGIDO
            return

        print(f"[{datetime.now(COLOMBIA_TZ)}] ¡{len(tareas_completadas)} tareas completadas encontradas! Preparando correos...")  # ← CORREGIDO

        from collections import defaultdict
        tareas_por_bar = defaultdict(list)
        for tarea in tareas_completadas:
            if tarea.administrador and tarea.administrador.bar:
                tareas_por_bar[tarea.administrador.bar].append(tarea)

        for bar, tareas_del_bar in tareas_por_bar.items():
            dueno = bar.dueno
            if not dueno or not dueno.correo:
                print(f"Bar {bar.nombre}: dueño sin correo → no se envía resumen")
                continue

            tareas_por_admin = defaultdict(list)
            for tarea in tareas_del_bar:
                tareas_por_admin[tarea.administrador].append(tarea)

            admins_data = []
            for admin, tareas_admin in tareas_por_admin.items():
                if not admin:
                    continue

                data_admin = schemas.TareasEmailData(
                    bar_nombre=bar.nombre,
                    administrador_nombre=admin.nombre,
                    mes_anterior="Mes Anterior",
                    tareas=[schemas.TareaCompletadaItem.from_orm(t) for t in tareas_admin]
                )
                admins_data.append(data_admin)

                if admin.correo:
                    html = schemas.generate_tareas_admin_html(data_admin)
                    send_email(
                        to_email=admin.correo,
                        subject=f"✅ Tus tareas completadas - {bar.nombre}",
                        html_content=html
                    )
                    print(f"Correo enviado a → {admin.nombre} ({admin.correo})")

            resumen = schemas.ResumenDuenoData(
                bar_nombre=bar.nombre,
                mes_anterior="Resumen Mensual",
                administradores=admins_data
            )
            html_dueno = schemas.generate_resumen_dueno_html(resumen)
            send_email(
                to_email=dueno.correo,
                subject=f"Resumen de tareas completadas - {bar.nombre}",
                html_content=html_dueno
            )
            print(f"Resumen enviado al dueño → {dueno.nombre} ({dueno.correo}) - {len(tareas_del_bar)} tareas")

        borradas = db.query(modelos.Tarea).filter(modelos.Tarea.estado == "completada").delete()
        db.commit()
        print(f"[{datetime.now(COLOMBIA_TZ)}] ¡ÉXITO TOTAL! {borradas} tareas completadas eliminadas permanentemente.")  # ← CORREGIDO

    except Exception as e:
        db.rollback()
        print(f"ERROR GRAVE: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()
@router.post("/inventario/guardar-con-factura")
async def guardar_inventario_con_factura(
    request: Request,
    bar_id: int = Form(...),
    tipo_usuario: str = Form(...),
    usuario_id: int = Form(...),
    aumentos: Optional[str] = Form(None),
    nuevos: Optional[str] = Form(None),
    factura: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    import json
    import base64
    
    # VALIDAR PERMISOS
    administrador_id = None
    dueno_id = None
    
    if tipo_usuario == "administrador":
        admin = db.query(Administrador).filter(
            Administrador.id == usuario_id,
            Administrador.bar_id == bar_id
        ).first()
        if not admin:
            raise HTTPException(status_code=403, detail="Administrador no autorizado")
        administrador_id = usuario_id
    else:
        bar_check = db.query(Bar).filter(Bar.id == bar_id, Bar.dueno_id == usuario_id).first()
        if not bar_check:
            raise HTTPException(status_code=403, detail="Dueño no autorizado")
        dueno_id = usuario_id
    
    # SUBIR PDF DE FACTURA A CLOUDINARY
    pdf_url = None
    nombre_archivo = None
    mime_type = "application/pdf"
    
    if factura and factura.filename:
        archivo_binario = await factura.read()
        nombre_archivo = factura.filename
        pdf_info = subir_pdf_a_cloudinary(archivo_binario, nombre_archivo)
        if pdf_info:
            pdf_url = pdf_info["url"]
            nombre_archivo = pdf_info["nombre"]
            mime_type = pdf_info["mime_type"]
    
    # DETERMINAR TIPO
    tipo_op = "aumento_stock"
    if nuevos and not aumentos:
        tipo_op = "nuevos_productos"
    elif nuevos and aumentos:
        tipo_op = "ambos"
    
    # CREAR FACTURA INVENTARIO
    now_colombia = datetime.now(COLOMBIA_TZ)
    
    nueva_factura_inv = FacturaInventario(
        bar_id=bar_id,
        administrador_id=administrador_id,
        dueno_id=dueno_id,
        tipo_operacion=tipo_op,
        archivo_factura=None,
        nombre_archivo=nombre_archivo,
        mime_type=mime_type,
        observaciones=pdf_url,
        fecha=now_colombia.date(),
        hora=now_colombia
    )
    db.add(nueva_factura_inv)
    db.flush()
    
    productos_nuevos_creados = []
    productos_aumentados = []
    
    # PROCESAR AUMENTOS
    if aumentos:
        try:
            lista_aumentos = json.loads(aumentos)
            for item in lista_aumentos:
                prod = db.query(Producto).filter(
                    Producto.id == item['producto_id'],
                    Producto.bar_id == bar_id
                ).first()
                if not prod:
                    continue
                
                cantidad_anterior = prod.cantidad
                prod.cantidad += int(item['cantidad'])
                
                productos_aumentados.append({
                    "id": prod.id,
                    "nombre": prod.nombre,
                    "cantidad_anterior": cantidad_anterior,
                    "cantidad_nueva": prod.cantidad,
                    "aumento": int(item['cantidad'])
                })
                
                detalle = DetalleFacturaInventario(
                    factura_inventario_id=nueva_factura_inv.id,
                    producto_id=prod.id,
                    nombre_producto=prod.nombre,
                    cantidad=item['cantidad'],
                    es_nuevo_producto=False
                )
                db.add(detalle)
        except Exception as e:
            print(f"❌ Error procesando aumentos: {e}")
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Error procesando aumentos: {str(e)}")
    
    # PROCESAR PRODUCTOS NUEVOS CON IMÁGENES
    if nuevos:
        try:
            lista_nuevos = json.loads(nuevos)
            form_data = await request.form()
            
            for item in lista_nuevos:
                index = item.get('index', 0)
                imagen_url_nueva = None
                
                imagen_key = f'imagen_{index}'
                
                if imagen_key in form_data:
                    imagen_file = form_data[imagen_key]
                    imagen_bytes = await imagen_file.read()
                    content_type = imagen_file.content_type or 'image/jpeg'
                    imagen_base64 = f"data:{content_type};base64,{base64.b64encode(imagen_bytes).decode('utf-8')}"
                    
                    imagen_url_nueva = subir_imagen_a_cloudinary(
                        imagen_base64, 
                        carpeta="productos",
                        bar_id=bar_id
                    )
                
                nuevo_prod = Producto(
                    nombre=item['nombre'],
                    precio=float(item['precio']),
                    cantidad=int(item['cantidad']),
                    imagen=imagen_url_nueva,
                    bar_id=bar_id,
                    estado='activo'
                )
                db.add(nuevo_prod)
                db.flush()
                
                productos_nuevos_creados.append({
                    "id": nuevo_prod.id,
                    "nombre": nuevo_prod.nombre,
                    "cantidad": nuevo_prod.cantidad,
                    "precio": float(nuevo_prod.precio),
                    "imagen": imagen_url_nueva
                })
                
                detalle = DetalleFacturaInventario(
                    factura_inventario_id=nueva_factura_inv.id,
                    producto_id=nuevo_prod.id,
                    nombre_producto=item['nombre'],
                    imagen_producto=imagen_url_nueva,
                    cantidad=int(item['cantidad']),
                    precio_unitario=float(item['precio']),
                    es_nuevo_producto=True
                )
                db.add(detalle)
                
        except json.JSONDecodeError as e:
            print(f"❌ Error decodificando JSON: {e}")
            db.rollback()
            raise HTTPException(status_code=400, detail="Formato JSON inválido")
        except Exception as e:
            print(f"❌ Error procesando productos nuevos: {e}")
            import traceback
            traceback.print_exc()
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    
    try:
        db.commit()
        print(f"✅ Inventario guardado (Factura ID: {nueva_factura_inv.id})")
    except Exception as e:
        db.rollback()
        print(f"❌ Error al commit: {e}")
        raise HTTPException(status_code=500, detail=f"Error guardando: {str(e)}")

    # === NOTIFICACIÓN EN TIEMPO REAL (LO MEJOR) ===
    await notify_bar(
        bar_id=bar_id,
        event_type="inventario_actualizado",
        data={
            "factura_inventario_id": nueva_factura_inv.id,
            "tipo_operacion": tipo_op,
            "tiene_pdf": bool(pdf_url),
            "nuevos_productos": productos_nuevos_creados,
            "productos_aumentados": productos_aumentados,
            "total_nuevos": len(productos_nuevos_creados),
            "total_aumentos": len(productos_aumentados)
        }
    )
    
    return {
        "mensaje": "Inventario actualizado con éxito",
        "factura_inventario_id": nueva_factura_inv.id
    }
from fastapi.responses import RedirectResponse

def create_tables_and_seed_data():
    """Crea la tabla GestorPrincipal y añade el usuario por defecto."""
    
    with Session(engine) as session:
        gestor_existente = session.query(GestorPrincipal).filter(
            GestorPrincipal.correo == "barrantessebastian261@gmail.com"
        ).first()

        if gestor_existente is None:
            print("Creando usuario Gestor Principal por defecto...")
            
            hashed_password = get_password_hash("123456")
            
            gestor_principal = GestorPrincipal(
                nombre="diego Sebastián barrantes",
                correo="barrantessebastian261@gmail.com",
                contraseña=hashed_password
            )
            
            session.add(gestor_principal)
            session.commit()
            print("Gestor Principal creado exitosamente.")

@router.post("/gestor_principal/login", response_model=GestorPrincipalLoginResponse, tags=["Gestores Principales"])
def login_gestor_principal(request: GestorPrincipalLoginRequest, db: Session = Depends(get_db)):
    """
    Inicia sesión para un Gestor Principal usando correo y contraseña.
    """
    # 1. Buscar al usuario por correo
    gestor = db.query(GestorPrincipal).filter(
        GestorPrincipal.correo == request.correo
    ).first()

    # 2. Verificar si el usuario existe
    if not gestor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Usuario no encontrado o credenciales incorrectas"
        )

    # 3. Verificar la contraseña (debe estar hasheada en la DB)
    if not pwd_context.verify(request.contraseña, gestor.contraseña):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Contraseña incorrecta"
        )

    # 4. Login exitoso: Devolver SOLO los campos de la tabla
    return GestorPrincipalLoginResponse(
        id=gestor.id,
        nombre=gestor.nombre,
        correo=gestor.correo
    )

@router.get("/duenos", response_model=List[DuenoOut])
def obtener_duenos(db: Session = Depends(get_db)):
    return db.query(modelos.Dueno).all()

@router.put("/duenos/{dueno_id}", response_model=DuenoOut)
def actualizar_dueno(
    dueno_id: int,
    dueno_update: DuenoUpdate,
    db: Session = Depends(get_db)
):
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == dueno_id).first()
    if not db_dueno:
        raise HTTPException(status_code=404, detail="Dueño no encontrado")

    update_data = dueno_update.dict(exclude_unset=True)

    # Validaciones de unicidad
    if "nombre" in update_data:
        existe = db.query(modelos.Dueno).filter(
            modelos.Dueno.nombre == update_data["nombre"],
            modelos.Dueno.id != dueno_id
        ).first()
        if existe:
            raise HTTPException(status_code=400, detail="Ya existe otro dueño con ese nombre")

    if "correo" in update_data:
        existe = db.query(modelos.Dueno).filter(
            modelos.Dueno.correo == update_data["correo"],
            modelos.Dueno.id != dueno_id
        ).first()
        if existe:
            raise HTTPException(status_code=400, detail="El correo ya está en uso por otro dueño")

    # Aplicar cambios
    for key, value in update_data.items():
        setattr(db_dueno, key, value)

    try:
        db.commit()
        db.refresh(db_dueno)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Error de integridad: dato duplicado")

    return db_dueno
@router.delete("/duenos/{dueno_id}")
async def eliminar_dueno(dueno_id: int, db: Session = Depends(get_db)):  # ← async
    db_dueno = db.query(modelos.Dueno).filter(modelos.Dueno.id == dueno_id).first()
    if not db_dueno:
        raise HTTPException(status_code=404, detail="Dueño no encontrado")
    
    try:
        print(f"\n🗑️ ELIMINANDO DUEÑO: {db_dueno.nombre} (ID: {dueno_id})")
        
        # Guardamos los bares antes de eliminar
        bares = db.query(Bar).filter(Bar.dueno_id == dueno_id).all()
        bar_ids = [bar.id for bar in bares]
        
        # 1. ELIMINAR IMAGEN DEL DUEÑO
        if db_dueno.imagen:
            print(f"   📸 Eliminando imagen del dueño...")
            eliminar_imagen_de_cloudinary(db_dueno.imagen)
        
        # 2. ELIMINAR IMÁGENES DE MUJERES ASOCIADAS
        mujeres = db.query(Mujer).filter(Mujer.dueno_id == dueno_id).all()
        print(f"   💃 Eliminando fotos de {len(mujeres)} mujeres...")
        for mujer in mujeres:
            if mujer.foto:
                eliminar_imagen_de_cloudinary(mujer.foto)
            if mujer.foto_examen:
                eliminar_imagen_de_cloudinary(mujer.foto_examen)
        
        # 3. ELIMINAR IMÁGENES DE TODOS LOS BARES Y SUS CONTENIDOS
        print(f"   🏢 Eliminando {len(bares)} bares y su contenido...")
        for bar in bares:
            if bar.imagen:
                eliminar_imagen_de_cloudinary(bar.imagen)
            
            productos = db.query(Producto).filter(Producto.bar_id == bar.id).all()
            for prod in productos:
                if prod.imagen:
                    eliminar_imagen_de_cloudinary(prod.imagen)
            
            admins = db.query(Administrador).filter(Administrador.bar_id == bar.id).all()
            for admin in admins:
                if admin.foto:
                    eliminar_imagen_de_cloudinary(admin.foto)
        
        # 4. ELIMINAR DUEÑO (cascade eliminará todo lo demás)
        print(f"   👤 Eliminando dueño de la base de datos...")
        db.delete(db_dueno)
        db.commit()
        
        print(f"✅ Dueño '{db_dueno.nombre}' y TODOS sus datos eliminados\n")
        
        # === NOTIFICACIÓN EN TIEMPO REAL (CRÍTICA) ===
        for bar_id in bar_ids:
            await notify_bar(
                bar_id=bar_id,
                event_type="dueno_eliminado",
                data={
                    "dueno_id": dueno_id,
                    "mensaje": "El dueño ha sido eliminado permanentemente. Todos los bares asociados han sido borrados.",
                    "accion_sugerida": "cerrar_sesion"  # El frontend puede cerrar WS y redirigir
                }
            )
        
        return {
            "detail": "Dueño y todos sus datos asociados eliminados correctamente",
            "detalles": {
                "dueño": db_dueno.nombre,
                "bares_eliminados": len(bares),
                "mujeres_eliminadas": len(mujeres)
            }
        }
        
    except Exception as e:
        db.rollback()
        print(f"❌ ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al eliminar el dueño: {str(e)}")
@router.get("/inventario/facturas/{bar_id}")
async def obtener_facturas_inventario(
    bar_id: int,
    limit: int = 20, 
    last_id: int | None = None, 
    db: Session = Depends(get_db)
):
    
    ZONA_LOCAL = pytz.timezone('America/Bogota')
    
    query = db.query(FacturaInventario).filter(
        FacturaInventario.bar_id == bar_id
    )

    if last_id is not None:
        query = query.filter(FacturaInventario.id < last_id)

    facturas = query.order_by(
        FacturaInventario.fecha.desc(),
        FacturaInventario.hora.desc(),
        FacturaInventario.id.desc() 
    ).limit(limit).all()

    if not facturas:
        return []

    resultado = []
    for factura in facturas:
        hora_utc_naive = factura.hora
        hora_utc_aware = hora_utc_naive.replace(tzinfo=pytz.utc) 
        hora_local = hora_utc_aware.astimezone(ZONA_LOCAL)
        
        detalles = db.query(DetalleFacturaInventario).filter(
            DetalleFacturaInventario.factura_inventario_id == factura.id
        ).all()
        
        total_aumentos = sum(1 for d in detalles if not d.es_nuevo_producto)
        total_nuevos = sum(1 for d in detalles if d.es_nuevo_producto)
        
        usuario_nombre = "Desconocido"
        if factura.administrador_id:
            admin = db.query(Administrador).get(factura.administrador_id)
            if admin: usuario_nombre = admin.nombre
        elif factura.dueno_id:
            dueno = db.query(Dueno).get(factura.dueno_id)
            if dueno: usuario_nombre = dueno.nombre

        resultado.append({
            "id": factura.id,
            "fecha": factura.fecha.isoformat(),
            "hora": hora_local.strftime("%I:%M %p").lstrip("0"),
            "hora_utc": factura.hora.isoformat(),
            "tipo_operacion": factura.tipo_operacion,
            "tiene_factura": factura.observaciones is not None,  # ← Ahora usamos observaciones (URL)
            "nombre_archivo": factura.nombre_archivo,
            "mime_type": factura.mime_type,
            "observaciones": factura.observaciones,  # ← Devuelve la URL del PDF
            "usuario_nombre": usuario_nombre,
            "total_aumentos": total_aumentos,
            "total_nuevos": total_nuevos
        })

    return resultado

# === ENDPOINT 2: Obtener detalles de una factura específica ===
@router.get("/inventario/factura/{factura_id}/detalles")
async def obtener_detalles_factura(
    factura_id: int,
    db: Session = Depends(get_db)
):
    """
    Obtiene los detalles de productos de una factura de inventario
    → Si es un aumento y no tiene imagen guardada, la toma del producto actual
    """
    detalles = db.query(DetalleFacturaInventario).filter(
        DetalleFacturaInventario.factura_inventario_id == factura_id
    ).all()
    
    resultado = []
    for detalle in detalles:
        imagen_final = detalle.imagen_producto
        
        if not detalle.es_nuevo_producto and detalle.producto_id and (not imagen_final or imagen_final.strip() == ""):
            producto_actual = db.query(Producto).filter(
                Producto.id == detalle.producto_id
            ).first()
            if producto_actual and producto_actual.imagen:
                imagen_final = producto_actual.imagen

        resultado.append({
            "id": detalle.id,
            "producto_id": detalle.producto_id,
            "nombre_producto": detalle.nombre_producto,
            "imagen_producto": imagen_final,
            "cantidad": detalle.cantidad,
            "precio_unitario": detalle.precio_unitario,
            "es_nuevo_producto": detalle.es_nuevo_producto
        })
    
    return resultado

# === ENDPOINT 3: Descargar factura adjunta ===
@router.get("/inventario/factura/{factura_id}/descargar")
async def descargar_factura(
    factura_id: int,
    db: Session = Depends(get_db)
):
    """
    Redirige a la URL del PDF en Cloudinary (ya no guardamos binario)
    """
    factura = db.query(FacturaInventario).filter(
        FacturaInventario.id == factura_id
    ).first()
    
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    
    if not factura.observaciones:  # ← La URL está en observaciones
        raise HTTPException(status_code=404, detail="Esta factura no tiene archivo adjunto")
    
    # Redirigimos directamente a Cloudinary (más rápido y sin cargar tu servidor)
    return RedirectResponse(url=factura.observaciones)
# === FUNCIÓN DE RESPALDO MENSUAL ===
def backup_y_limpiar_facturas_inventario_mensual():
    from datetime import datetime, timezone
    from app.vistas import send_email

    db: Session = next(get_db())
    try:
        print("INICIANDO RESPALDO DEFINITIVO - CONTROL AS")

        def formato_tiempo_relativo(fecha, hora):
            if not fecha:
                return "Fecha no disponible"
            
            if isinstance(hora, datetime):
                fecha_hora = hora
            elif isinstance(hora, type(hora)) and hasattr(hora, 'hour'):
                fecha_hora = datetime.combine(fecha, hora)
            else:
                fecha_hora = fecha if isinstance(fecha, datetime) else datetime.combine(fecha, datetime.min.time())
            
            meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
                    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
            return f"{fecha_hora.day} de {meses[fecha_hora.month-1]} de {fecha_hora.year}"

        bares = db.query(modelos.Bar).all()

        for bar in bares:
            if not bar.dueno or not bar.dueno.correo:
                continue

            facturas = db.query(modelos.FacturaInventario).filter(
                modelos.FacturaInventario.bar_id == bar.id
            ).order_by(modelos.FacturaInventario.fecha.desc(), modelos.FacturaInventario.hora.desc()).all()

            if not facturas:
                continue

            print(f"{bar.nombre} → {len(facturas)} movimientos encontrados")

            movimientos_html = ""
            total_movimientos = 0

            for factura in facturas:
                detalles = db.query(modelos.DetalleFacturaInventario).filter(
                    modelos.DetalleFacturaInventario.factura_inventario_id == factura.id
                ).all()

                total_movimientos += len(detalles)

                usuario = "Dueño del local"
                if factura.administrador_id:
                    admin = db.query(modelos.Administrador).get(factura.administrador_id)
                    usuario = admin.nombre if admin else "Administrador"
                elif factura.dueno_id:
                    usuario = bar.dueno.nombre

                tiempo = formato_tiempo_relativo(factura.fecha, factura.hora)

                filas_productos = ""
                for det in detalles:
                    tipo = "Nuevo Producto" if det.es_nuevo_producto else "Aumento de Stock"
                    icono = "🆕" if det.es_nuevo_producto else "📈"
                    color_badge = "#ec4899" if det.es_nuevo_producto else "#3b82f6"
                    precio = f"${det.precio_unitario:,.0f}".replace(",", ".") if det.precio_unitario else "—"
                    
                    filas_productos += f"""
                    <tr style="border-bottom: 1px solid #f3f4f6;">
                        <td style="padding: 16px;">
                            <div style="display: inline-block; background: {color_badge}; color: white; padding: 5px 12px; border-radius: 16px; font-size: 0.8em; font-weight: 600;">
                                {icono} {tipo}
                            </div>
                        </td>
                        <td style="padding: 16px; font-size: 1em; font-weight: 600; color: #1f2937;">{det.nombre_producto}</td>
                        <td style="padding: 16px; text-align: center;">
                            <span style="background: #fce7f3; color: #ec4899; padding: 6px 14px; border-radius: 10px; font-weight: 700; font-size: 1em;">
                                {det.cantidad}
                            </span>
                        </td>
                        <td style="padding: 16px; text-align: right; font-size: 1em; font-weight: 700; color: #059669;">{precio}</td>
                    </tr>
                    """

                movimientos_html += f"""
                <div style="margin: 20px 0; background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 2px 12px rgba(0,0,0,0.08); border: 1px solid #f3f4f6;">
                    <div style="background: linear-gradient(135deg, #f9fafb 0%, #f3f4f6 100%); padding: 12px 20px; border-bottom: 2px solid #e5e7eb;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="color: #6b7280; font-size: 0.85em; font-weight: 600;">
                                📋 ID Factura: <span style="color: #1f2937; font-weight: 700;">#{factura.id}</span>
                            </span>
                            <span style="color: #6b7280; font-size: 0.85em; font-weight: 600;">
                                🏪 Bar ID: <span style="color: #1f2937; font-weight: 700;">#{bar.id}</span>
                            </span>
                        </div>
                    </div>
                    <div style="background: linear-gradient(135deg, #1f2937 0%, #111827 100%); padding: 20px 24px;">
                        <div style="display: inline-block; background: rgba(236,72,152,0.2); border: 2px solid #ec4899; padding: 4px 12px; border-radius: 16px; margin-bottom: 8px;">
                            <span style="color: #ec4899; font-size: 0.75em; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px;">Registrado por</span>
                        </div>
                        <h3 style="margin: 0; font-size: 1.3em; color: white; font-weight: 700;">{usuario}</h3>
                        <p style="margin: 8px 0 0; color: #9ca3af; font-size: 0.9em; font-weight: 500;">
                            📅 {tiempo}
                        </p>
                    </div>
                    <div style="padding: 0;">
                        <table style="width: 100%; border-collapse: collapse;">
                            <thead>
                                <tr style="background: linear-gradient(135deg, #f9fafb 0%, #f3f4f6 100%); border-bottom: 2px solid #e5e7eb;">
                                    <th style="padding: 14px 16px; text-align: left; font-size: 0.85em; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: 0.5px;">Tipo</th>
                                    <th style="padding: 14px 16px; text-align: left; font-size: 0.85em; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: 0.5px;">Producto</th>
                                    <th style="padding: 14px 16px; text-align: center; font-size: 0.85em; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: 0.5px;">Cantidad</th>
                                    <th style="padding: 14px 16px; text-align: right; font-size: 0.85em; font-weight: 700; color: #6b7280; text-transform: uppercase; letter-spacing: 0.5px;">Precio</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filas_productos}
                            </tbody>
                        </table>
                    </div>
                </div>
                """

            html = f"""
            <!DOCTYPE html>
            <html lang="es">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>CONTROL AS - Respaldo de Inventario</title>
            </head>
            <body style="margin: 0; padding: 0; background: linear-gradient(135deg, #f3f4f6 0%, #e5e7eb 100%); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;">
                <div style="max-width: 800px; margin: 30px auto; background: white; border-radius: 20px; overflow: hidden; box-shadow: 0 15px 50px rgba(0,0,0,0.12);">
                    <div style="background: linear-gradient(135deg, #111827 0%, #1f2937 100%); padding: 30px 24px; text-align: center;">
                        <div style="background: white; width: 60px; height: 60px; margin: 0 auto 16px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.8em; box-shadow: 0 6px 20px rgba(0,0,0,0.2);">
                            📊
                        </div>
                        <h1 style="margin: 0; font-size: 1.8em; color: white; font-weight: 800;">CONTROL AS</h1>
                        <p style="margin: 10px 0 0; font-size: 0.95em; color: #9ca3af; font-weight: 500;">Respaldo Mensual de Inventario</p>
                        <div style="margin-top: 20px; background: rgba(255,255,255,0.1); padding: 16px 24px; border-radius: 12px; border: 2px solid rgba(236,72,152,0.3);">
                            <div style="color: #ec4899; font-size: 0.85em; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 6px;">
                                🏪 Establecimiento
                            </div>
                            <div style="color: white; font-size: 1.5em; font-weight: 800; margin-bottom: 8px;">
                                {bar.nombre}
                            </div>
                            <div style="color: #9ca3af; font-size: 0.9em; font-weight: 600;">
                                ID del Bar: <span style="color: #ec4899; font-weight: 700;">#{bar.id}</span>
                            </div>
                        </div>
                    </div>
                    <div style="padding: 30px 24px;">
                        <h2 style="margin: 0 0 20px; font-size: 1.3em; color: #111827; font-weight: 700;">Movimientos de tus Administradores</h2>
                        {movimientos_html}
                    </div>
                    <div style="background: linear-gradient(135deg, #f9fafb 0%, #f3f4f6 100%); padding: 30px; text-align: center; border-top: 2px solid #e5e7eb;">
                        <div style="display: inline-block; background: #10b981; color: white; padding: 10px 24px; border-radius: 25px; font-weight: 700; font-size: 1em; margin-bottom: 16px;">
                            ✓ Respaldo Completado
                        </div>
                        <p style="margin: 0; color: #6b7280; font-size: 0.95em; line-height: 1.6;">
                            Toda la información ha sido respaldada con éxito y eliminada de la base de datos.<br>
                            <strong>Tu sistema ahora está optimizado y funcionando al máximo rendimiento.</strong>
                        </p>
                    </div>
                    <div style="background: #111827; padding: 24px; text-align: center;">
                        <p style="margin: 0; color: #9ca3af; font-size: 0.9em;">
                            <strong style="color: white;">CONTROL AS</strong> • Sistema de Gestión Premium<br>
                            {datetime.now(COLOMBIA_TZ).strftime('%d de %B de %Y • %H:%M')}  # ← CORREGIDO
                        </p>
                    </div>
                </div>
            </body>
            </html>
            """

            send_email(
                to_email=bar.dueno.correo,
                subject=f"📊 CONTROL AS - Respaldo Completo: {bar.nombre} (ID #{bar.id}) • {total_movimientos} movimientos",
                html_content=html
            )

            # BORRAR TODO
            for factura in facturas:
                db.query(modelos.DetalleFacturaInventario).filter(
                    modelos.DetalleFacturaInventario.factura_inventario_id == factura.id
                ).delete()
                db.delete(factura)
            db.commit()

            print(f"✅ ÉXITO TOTAL → {bar.nombre} (ID #{bar.id}) ({total_movimientos} movimientos respaldados)")

    except Exception as e:
        db.rollback()
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

@router.post("/gestor_principal/forgot-password")
def gestor_forgot_password(request: schemas.ForgotPasswordRequest, db: Session = Depends(get_db)):
    """
    Envía código de recuperación al correo del Gestor Principal
    """
    gestor = db.query(modelos.GestorPrincipal).filter(modelos.GestorPrincipal.correo == request.correo).first()
    if not gestor:
        return {"message": "Si el correo está registrado, recibirás un código para restablecer tu contraseña."}

    # Generar código de 6 dígitos
    import secrets
    from datetime import datetime, timedelta

    reset_code = f"{secrets.randbelow(1000000):06d}"
    expires_at = datetime.now(COLOMBIA_TZ) + timedelta(minutes=15)  # ← CORREGIDO

    # Eliminar tokens anteriores del gestor (usamos dueno_id NULL para identificarlo)
    db.query(modelos.PasswordResetToken).filter(modelos.PasswordResetToken.dueno_id.is_(None)).delete()
    db.commit()

    # Guardar nuevo token (reutilizamos la tabla, pero con dueno_id NULL)
    new_token = modelos.PasswordResetToken(
        token=reset_code,
        dueno_id=None,  # Esto lo diferencia de los tokens de dueños
        expires_at=expires_at
    )
    db.add(new_token)
    db.commit()

    # Correo bonito
    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: sans-serif; background: #f0f2f5; padding: 20px; }}
            .container {{ max-width: 600px; margin: auto; background: white; padding: 30px; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); text-align: center; }}
            .header {{ background: #667eea; color: white; padding: 20px; border-radius: 10px 10px 0 0; margin: -30px -30px 30px -30px; }}
            .code {{ font-size: 36px; font-weight: bold; color: #667eea; letter-spacing: 8px; margin: 30px 0; background: #f0f0ff; padding: 15px; border-radius: 10px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Control AS - Panel Administrador</h1>
            </div>
            <h2>¡Hola {gestor.nombre}!</h2>
            <p>Solicitaste recuperar tu contraseña.</p>
            <p>Tu código de verificación es:</p>
            <div class="code">{reset_code}</div>
            <p>Este código expira en 15 minutos.</p>
            <p>Si no solicitaste esto, ignora este mensaje.</p>
        </div>
    </body>
    </html>
    """

    try:
        send_email(
            to_email=gestor.correo,
            subject="🔑 Recuperación de contraseña - Control AS",
            html_content=html_content
        )
    except Exception as e:
        print(f"Error enviando correo: {e}")

    return {"message": "Si el correo está registrado, recibirás un código para restablecer tu contraseña."}


@router.post("/gestor_principal/reset-password")
def gestor_reset_password(request: schemas.ResetPasswordRequest, db: Session = Depends(get_db)):
    """
    Cambia la contraseña del Gestor Principal
    """
    from datetime import datetime

    db_token = db.query(modelos.PasswordResetToken).filter(
        modelos.PasswordResetToken.token == request.token,
        modelos.PasswordResetToken.dueno_id.is_(None)
    ).first()

    if not db_token:
        raise HTTPException(status_code=400, detail="Código inválido o ya utilizado.")

    if db_token.expires_at < datetime.now(COLOMBIA_TZ):  # ← CORREGIDO
        db.delete(db_token)
        db.commit()
        raise HTTPException(status_code=400, detail="El código ha expirado.")

    # Como solo hay un Gestor Principal, lo buscamos directamente
    gestor = db.query(modelos.GestorPrincipal).first()
    if not gestor:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    # Cambiar contraseña
    hashed_password = pwd_context.hash(request.nueva_contraseña)
    gestor.contraseña = hashed_password
    db.commit()

    # Eliminar token usado
    db.delete(db_token)
    db.commit()

    return {"message": "¡Contraseña actualizada exitosamente!"}


# Después del endpoint forgot-password
@router.post("/gestor_principal/verify-reset-code")
def gestor_verify_reset_code(request: schemas.VerifyCodeRequest, db: Session = Depends(get_db)):
    """
    Verifica si el código de recuperación es válido (sin cambiar contraseña)
    """
    from datetime import datetime

    db_token = db.query(modelos.PasswordResetToken).filter(
        modelos.PasswordResetToken.token == request.token,
        modelos.PasswordResetToken.dueno_id.is_(None)
    ).first()

    if not db_token:
        raise HTTPException(status_code=400, detail="Código inválido o ya utilizado.")

    if db_token.expires_at < datetime.now(COLOMBIA_TZ):  # ← CORREGIDO
        db.delete(db_token)
        db.commit()
        raise HTTPException(status_code=400, detail="El código ha expirado.")

    return {"message": "Código válido", "token": request.token}


@router.get("/gestor_principal", response_model=GestorPrincipalOut)
def obtener_gestor_principal(db: Session = Depends(get_db)):
    """Obtiene los datos del único Gestor Principal"""
    gestor = db.query(GestorPrincipal).first()
    if not gestor:
        raise HTTPException(status_code=404, detail="Gestor Principal no encontrado")
    return gestor


@router.put("/gestor_principal/update", response_model=GestorPrincipalOut)
def actualizar_gestor_principal(
    nombre: Optional[str] = Form(None),
    correo: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """Actualiza nombre y/o correo del Gestor Principal"""
    gestor = db.query(GestorPrincipal).first()
    if not gestor:
        raise HTTPException(status_code=404, detail="Gestor Principal no encontrado")

    # Validar correo único si se está cambiando
    if correo and correo != gestor.correo:
        if db.query(GestorPrincipal).filter(GestorPrincipal.correo == correo).first():
            raise HTTPException(status_code=400, detail="El correo ya está en uso")

    # Aplicar cambios
    if nombre:
        gestor.nombre = nombre
    if correo:
        gestor.correo = correo

    db.commit()
    db.refresh(gestor)
    return gestor


@router.put("/gestor_principal/password")
def cambiar_contraseña_gestor(
    password_data: GestorPrincipalPasswordUpdate,
    db: Session = Depends(get_db)
):
    """Cambia la contraseña del Gestor Principal"""
    gestor = db.query(GestorPrincipal).first()
    if not gestor:
        raise HTTPException(status_code=404, detail="Gestor Principal no encontrado")

    # Verificar contraseña actual
    if not pwd_context.verify(password_data.current_password, gestor.contraseña):
        raise HTTPException(status_code=401, detail="Contraseña actual incorrecta")

    # Validar que la nueva contraseña tenga al menos 6 caracteres
    if len(password_data.new_password) < 6:
        raise HTTPException(status_code=400, detail="La nueva contraseña debe tener al menos 6 caracteres")

    # Actualizar contraseña
    gestor.contraseña = pwd_context.hash(password_data.new_password)
    db.commit()

    return {"message": "Contraseña actualizada exitosamente"}


@router.post("/gestor_principal/verify-password")
def verificar_contraseña_gestor(
    password_data: schemas.GestorPasswordCheck,  # ← Usar el schema específico
    db: Session = Depends(get_db)
):
    """Verifica si la contraseña actual del Gestor Principal es correcta"""
    gestor = db.query(GestorPrincipal).first()
   
    if not gestor:
        raise HTTPException(status_code=404, detail="Gestor Principal no encontrado")
    
    if not pwd_context.verify(password_data.password, gestor.contraseña):
        raise HTTPException(status_code=401, detail="Contraseña incorrecta")
    
    return {"message": "Contraseña verificada exitosamente"}



@router.websocket("/ws/{bar_id}")
async def websocket_endpoint(websocket: WebSocket, bar_id: int):
    await manager.connect(websocket, bar_id)
    try:
        while True:
            # Mantener conexión viva (opcional: recibir ping)
            await websocket.receive_text()
    except Exception:
        manager.disconnect(websocket, bar_id)




# ====================== ENDPOINTS VENTA 1x1 ======================

def _norm_nombre(nombre):
    return (nombre or "").strip().lower()

def _partes_nombre(nombre):
    return _norm_nombre(nombre).replace("-", " ").replace("/", " ").split()

def _es_media_o_botella(nombre):
    n = (nombre or "").strip().lower()
    return (
        n in ("media", "botella", "medias", "botellas")
        or n.startswith("media ")
        or n.startswith("botella ")
        or "media" in n
        or "botella" in n
    )
def _es_agua_nombre(nombre):
    partes = _partes_nombre(nombre)
    return "agua" in partes
def sincronizar_agua_turno(db, turno):
    productos = db.query(modelos.Producto).filter(
        modelos.Producto.bar_id == turno.bar_id
    ).all()
    agua = next((p for p in productos if _es_agua_nombre(p.nombre)), None)

    ventas = db.query(modelos.VentaDetalle).filter(
        modelos.VentaDetalle.turno_id == turno.id
    ).all()
    vendidos = sorted({(v.nombre_producto or "").strip() for v in ventas})
    unidades_bebida = sum((v.cantidad or 0) for v in ventas if _es_media_o_botella(v.nombre_producto))
    unidades_agua = sum((v.cantidad or 0) for v in ventas if _es_agua_nombre(v.nombre_producto))
    faltan = max(0, unidades_bebida - unidades_agua)

    print(
        "SYNC AGUA",
        "turno", turno.id,
        "bebidas", unidades_bebida,
        "aguas", unidades_agua,
        "faltan", faltan,
        "vendidos", vendidos,
        "agua", None if not agua else agua.nombre,
    )

    if unidades_bebida == 0:
        return None

    if not agua:
        return (
            "Backend agua-v3 activo. "
            f"Hay {unidades_bebida} medias/botellas, pero no existe un producto llamado agua. "
            f"Productos del bar: {', '.join(p.nombre for p in productos)}."
        )

    precio = float(agua.precio or 0)
    avisos = ["Backend agua-v3 activo."]

    if faltan > 0:
        stock = agua.cantidad or 0
        agua.cantidad = max(0, stock - faltan)
        subtotal = faltan * precio
        db.add(modelos.VentaDetalle(
            turno_id=turno.id,
            producto_id=agua.id,
            nombre_producto=agua.nombre,
            precio_unitario=agua.precio,
            cantidad=faltan,
            subtotal=subtotal,
            metodo_pago="efectivo",
            mesero_nombre="Agua automática",
        ))
        turno.total_efectivo = (turno.total_efectivo or 0) + subtotal
        avisos.append(f"Agregué {faltan} de {agua.nombre} a vendidos.")
        if stock < faltan:
            avisos.append(f"Solo había {stock} en stock.")

    precio_gasto = unidades_bebida * precio
    gastos = db.query(modelos.GastoTurno).filter(
        modelos.GastoTurno.turno_id == turno.id
    ).all()
    gasto = next((g for g in gastos if _norm_nombre(g.concepto) in ("agua", "menaje")), None)
    anterior = float(gasto.precio or 0) if gasto else 0
    if not gasto:
        db.add(modelos.GastoTurno(
            turno_id=turno.id,
            concepto="Agua",
            precio=precio_gasto
        ))
    else:
        gasto.concepto = "Agua"
        gasto.precio = precio_gasto
    turno.total_gastos = (turno.total_gastos or 0) - anterior + precio_gasto
    turno.total_ingresos = (turno.total_efectivo or 0) + (turno.total_transferencia or 0)
    db.commit()
    db.expire(turno)

    if faltan > 0:
        avisos.append(
            f"Gasto Agua = {unidades_bebida} × {int(precio)} = {int(precio_gasto)}. "
            f"Producto: {agua.nombre}."
        )
        return " ".join(avisos)
    return None


def valor_turno_por_hora(momento=None):
    """De 8:00 a 8:59 pm vale 40000. De 9:00 a 9:59 pm vale 20000. Cualquier otra hora vale 0."""
    momento = momento or datetime.now(COLOMBIA_TZ)
    if momento.tzinfo is None:
        momento = COLOMBIA_TZ.localize(momento)
    else:
        momento = momento.astimezone(COLOMBIA_TZ)
    minutos = momento.hour * 60 + momento.minute
    if 20 * 60 <= minutos < 21 * 60:
        return 40000.0
    if 21 * 60 <= minutos < 22 * 60:
        return 20000.0
    return 0.0

def _es_concepto_turnos(concepto):
    return (concepto or "").strip().lower() in (
        "turnos",
        "turnos mujeres",
        "turno mujeres",
        "turnos de mujeres",
    )


def _serializar_turnos_mujeres(turnos):
    salida = []
    for t in turnos:
        mujer = t.mujer
        salida.append({
            "id": t.id,
            "hora_entrada": t.hora_entrada.isoformat() if t.hora_entrada else None,
            "valor_turno": float(t.valor_turno or 0),
            "estado": t.estado,
            "mujer": {
                "id": mujer.id if mujer else None,
                "nombre": mujer.nombre if mujer else "Sin nombre",
                "foto": mujer.foto if mujer else None,
            },
        })
    return salida


def turnos_mujeres_de(db, turno_id, solo_activos=True):
    consulta = db.query(modelos.TurnoMujer).options(
        joinedload(modelos.TurnoMujer.mujer)
    ).filter(modelos.TurnoMujer.turno_venta_id == turno_id)
    if solo_activos:
        consulta = consulta.filter(modelos.TurnoMujer.estado == "activo")
    return consulta.order_by(modelos.TurnoMujer.hora_entrada.asc()).all()
def _momento(valor):
    if valor is None:
        return None
    if valor.tzinfo is None:
        return COLOMBIA_TZ.localize(valor)
    return valor.astimezone(COLOMBIA_TZ)


def _cerrar_turnos_viejos(db, bar_id, horas=18):
    """Cierra turnos que se quedaron abiertos de otra noche. No borra sus ventas."""
    ahora = datetime.now(COLOMBIA_TZ)
    limite = ahora - timedelta(hours=horas)
    abiertos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == bar_id,
        modelos.TurnoVenta.estado == "abierto",
    ).all()
    cerro = False
    for turno in abiertos:
        inicio = _momento(turno.fecha_inicio)
        if inicio is not None and inicio < limite:
            turno.estado = "cerrado"
            turno.fecha_fin = ahora
            if turno.total_neto is None:
                turno.total_neto = (turno.total_ingresos or 0) - (turno.total_gastos or 0)
            cerro = True
    if cerro:
        db.commit()
    return cerro

def sincronizar_gasto_turnos_mujeres(db, turno):
    """Suma las mujeres de todos los turnos abiertos del bar y deja un solo gasto Turnos en el más reciente."""
    abiertos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == turno.bar_id,
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoVenta.id.desc()).all()
    if not abiertos:
        abiertos = [turno]
    destino = abiertos[0]
    ids = [item.id for item in abiertos]
    todos = db.query(modelos.TurnoMujer).filter(
        modelos.TurnoMujer.turno_venta_id.in_(ids),
        modelos.TurnoMujer.estado.in_(["activo", "pagado"]),
    ).all()
    total = float(sum((m.valor_turno or 0) for m in todos))
    gastos = db.query(modelos.GastoTurno).filter(
        modelos.GastoTurno.turno_id.in_(ids)
    ).all()
    por_turno = {item.id: item for item in abiertos}
    for gasto in [g for g in gastos if _es_concepto_turnos(g.concepto)]:
        dueno = por_turno.get(gasto.turno_id)
        if dueno is not None:
            dueno.total_gastos = max(0, (dueno.total_gastos or 0) - float(gasto.precio or 0))
        db.delete(gasto)
    db.flush()
    if total <= 0:
        db.commit()
        return None
    gasto = modelos.GastoTurno(turno_id=destino.id, concepto="Turnos", precio=total)
    db.add(gasto)
    destino.total_gastos = (destino.total_gastos or 0) + total
    db.commit()
    db.refresh(gasto)
    return gasto
@router.post("/venta_1x1/iniciar_turno")
def iniciar_turno(payload: dict, db: Session = Depends(get_db)):
    _cerrar_turnos_viejos(db, payload["bar_id"])
    existente = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == payload["bar_id"],
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoVenta.id.desc()).first()
    if existente:
        return {"turno_id": existente.id}

    turno = modelos.TurnoVenta(
        bar_id=payload["bar_id"],
        administrador_id=payload["administrador_id"],
        fecha_inicio=datetime.now(COLOMBIA_TZ),
        estado="abierto"
    )
    db.add(turno)
    db.commit()
    db.refresh(turno)
    return {"turno_id": turno.id}

@router.post("/venta_1x1/registrar_venta")
def registrar_venta(payload: dict, db: Session = Depends(get_db)):
    turno = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.id == payload["turno_id"]
    ).first()
    if not turno or turno.estado != "abierto":
        raise HTTPException(status_code=400, detail="Turno no válido")

    producto = db.query(modelos.Producto).filter(
        modelos.Producto.id == payload["producto_id"]
    ).first()
    cantidad = int(payload["cantidad"])
    if not producto or (producto.cantidad or 0) < cantidad:
        raise HTTPException(status_code=400, detail="Stock insuficiente")

    nombre = (producto.nombre or "").strip().lower()
    lleva_agua = nombre in ("media", "botella") or nombre.startswith("media ") or nombre.startswith("botella ")
    print("VENTA 1x1 producto:", repr(producto.nombre), "lleva_agua:", lleva_agua)

    agua = None
    if lleva_agua:
        productos_bar = db.query(modelos.Producto).filter(
            modelos.Producto.bar_id == producto.bar_id
        ).all()
        agua = next((
            p for p in productos_bar
            if (p.nombre or "").strip().lower() in ("agua",) or (p.nombre or "").strip().lower().startswith("agua ")
        ), None)
        if not agua:
            raise HTTPException(status_code=400, detail="No existe el producto 'agua' en este bar.")
        if (agua.cantidad or 0) < cantidad:
            raise HTTPException(
                status_code=400,
                detail=f"No hay suficiente agua. Hay {agua.cantidad or 0} y se necesitan {cantidad}."
            )

    venta = modelos.VentaDetalle(
        turno_id=payload["turno_id"],
        producto_id=payload["producto_id"],
        nombre_producto=payload["nombre_producto"],
        precio_unitario=payload["precio_unitario"],
        cantidad=cantidad,
        subtotal=payload["subtotal"],
        metodo_pago=payload["metodo_pago"],
        mesero_id=payload.get("mesero_id"),
        mesero_nombre=payload.get("mesero_nombre")
    )
    db.add(venta)
    producto.cantidad -= cantidad

    if payload["metodo_pago"] == "efectivo":
        turno.total_efectivo = (turno.total_efectivo or 0) + payload["subtotal"]
    else:
        turno.total_transferencia = (turno.total_transferencia or 0) + payload["subtotal"]

    respuesta_agua = None

    if lleva_agua and agua:
        subtotal_agua = cantidad * float(agua.precio or 0)
        venta_agua = modelos.VentaDetalle(
            turno_id=payload["turno_id"],
            producto_id=agua.id,
            nombre_producto=agua.nombre,
            precio_unitario=agua.precio,
            cantidad=cantidad,
            subtotal=subtotal_agua,
            metodo_pago=payload["metodo_pago"],
            mesero_id=payload.get("mesero_id"),
            mesero_nombre=payload.get("mesero_nombre")
        )
        db.add(venta_agua)
        agua.cantidad -= cantidad

        if payload["metodo_pago"] == "efectivo":
            turno.total_efectivo = (turno.total_efectivo or 0) + subtotal_agua
        else:
            turno.total_transferencia = (turno.total_transferencia or 0) + subtotal_agua

        db.flush()

        vendidas = db.query(modelos.VentaDetalle).filter(
            modelos.VentaDetalle.turno_id == turno.id
        ).all()
        unidades = sum(
            v.cantidad for v in vendidas
            if (v.nombre_producto or "").strip().lower() in ("media", "botella")
            or (v.nombre_producto or "").strip().lower().startswith(("media ", "botella "))
        )
        precio_agua = unidades * float(agua.precio or 0)

        gastos_turno = db.query(modelos.GastoTurno).filter(
            modelos.GastoTurno.turno_id == turno.id
        ).all()
        gasto_agua = next((
            g for g in gastos_turno
            if (g.concepto or "").strip().lower() == "agua"
        ), None)
        anterior = gasto_agua.precio if gasto_agua else 0
        if not gasto_agua:
            gasto_agua = modelos.GastoTurno(
                turno_id=turno.id,
                concepto="Agua",
                precio=precio_agua
            )
            db.add(gasto_agua)
        else:
            gasto_agua.concepto = "Agua"
            gasto_agua.precio = precio_agua

        turno.total_gastos = (turno.total_gastos or 0) - anterior + precio_agua
        db.flush()

        respuesta_agua = {
            "venta_id": venta_agua.id,
            "producto_id": agua.id,
            "nombre": agua.nombre,
            "imagen": agua.imagen,
            "precio_unitario": agua.precio,
            "cantidad": cantidad,
            "subtotal": subtotal_agua,
            "stock_restante": agua.cantidad,
            "mesero_nombre": payload.get("mesero_nombre"),
            "gasto": {
                "id": gasto_agua.id,
                "concepto": "Agua",
                "precio": precio_agua
            }
        }

    turno.total_ingresos = (turno.total_efectivo or 0) + (turno.total_transferencia or 0)
    db.commit()

    return {
        "ok": True,
        "stock_restante": producto.cantidad,
        "agua": respuesta_agua
    }
@router.post("/venta_1x1/cerrar_turno")
def cerrar_turno(payload: dict, db: Session = Depends(get_db)):
    turno = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == payload["turno_id"]).first()
    if not turno:
        raise HTTPException(status_code=404, detail="Turno no encontrado")
    if turno.estado != "abierto":
        raise HTTPException(status_code=400, detail="Ese turno ya está cerrado")

    _cerrar_turnos_viejos(db, turno.bar_id)
    db.refresh(turno)
    if turno.estado != "abierto":
        return {"ok": True, "mensaje": "Ese turno era de otra noche y ya quedó cerrado"}

    ids = _ids_turnos_abiertos(db, turno.id)
    mujeres_activas = db.query(modelos.TurnoMujer).options(
        joinedload(modelos.TurnoMujer.mujer)
    ).filter(
        modelos.TurnoMujer.turno_venta_id.in_(ids),
        modelos.TurnoMujer.estado == "activo",
    ).all()
    if mujeres_activas:
        nombres = []
        for mujer_turno in mujeres_activas:
            mujer = mujer_turno.mujer
            nombres.append(mujer.nombre if mujer and mujer.nombre else "Sin nombre")
        raise HTTPException(
            status_code=400,
            detail="No puedes cerrar el turno. Falta pagar a: " + ", ".join(nombres)
        )

    resumen = resumen_mujeres_de(db, turno.id, noche_completa=True)

    ahora = datetime.now(COLOMBIA_TZ)
    otros = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == turno.bar_id,
        modelos.TurnoVenta.estado == "abierto",
        modelos.TurnoVenta.id != turno.id,
    ).all()
    for otro in otros:
        otro.estado = "cerrado"
        otro.fecha_fin = ahora
        if otro.total_neto is None:
            otro.total_neto = (otro.total_ingresos or 0) - (otro.total_gastos or 0)

    turno.fecha_fin = ahora
    turno.total_ingresos = payload["total_ingresos"]
    turno.total_efectivo = payload["total_efectivo"]
    turno.total_transferencia = payload["total_transferencia"]
    turno.total_gastos = payload["total_gastos"]
    turno.total_neto = payload["total_neto"]
    turno.estado = "cerrado"

    gastos_actuales = db.query(modelos.GastoTurno).filter(
        modelos.GastoTurno.turno_id == turno.id
    ).all()
    for g in payload.get("gastos", []):
        concepto = (g.get("concepto") or "").strip()
        if concepto.lower() in ("agua", "menaje"):
            existente = next((
                x for x in gastos_actuales
                if (x.concepto or "").strip().lower() in ("agua", "menaje")
            ), None)
            if existente:
                existente.precio = g["precio"]
                existente.concepto = "Agua"
                continue
            concepto = "Agua"
        elif _es_concepto_turnos(concepto):
            existente = next((x for x in gastos_actuales if _es_concepto_turnos(x.concepto)), None)
            if existente:
                existente.precio = g["precio"]
                existente.concepto = "Turnos"
                continue
            concepto = "Turnos"
        elif concepto.lower() == "shows" or _es_gasto_coronita(concepto):
            bajo = concepto.lower()
            existente = next((
                x for x in gastos_actuales
                if ((x.concepto or "").strip().lower() == "shows" and bajo == "shows")
                or ((x.concepto or "").strip().lower().startswith("fichas de coronita") and bajo.startswith("fichas de coronita"))
            ), None)
            if existente:
                existente.precio = g["precio"]
                existente.concepto = "Shows" if bajo == "shows" else concepto
                continue
        db.add(modelos.GastoTurno(
            turno_id=turno.id,
            concepto=concepto,
            precio=g["precio"]
        ))

    db.commit()
    return {"ok": True, "mensaje": "Noche cerrada. Las mujeres quedan libres para el próximo turno.", "resumen": resumen}
# ====================== VENTA 1x1 - MULTI DISPOSITIVO ======================

@router.get("/venta_1x1/ping")
def ping_venta_1x1():
    return {"ok": True, "version": "agua-v3", "mensaje": "Backend nuevo de agua está activo"}
@router.get("/venta_1x1/turno_abierto/{bar_id}/{administrador_id}")
def obtener_turno_abierto(bar_id: int, administrador_id: int, db: Session = Depends(get_db)):
    _cerrar_turnos_viejos(db, bar_id)
    abiertos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == bar_id,
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoVenta.id.desc()).all()
    if not abiertos:
        return {"existe": False, "version": "agua-v3"}

    turno = abiertos[0]
    aviso = sincronizar_agua_turno(db, turno)
    sincronizar_gasto_turnos_mujeres(db, turno)
    sincronizar_gasto_shows(db, turno)
    sincronizar_gasto_coronitas(db, turno)
    sincronizar_gasto_trago(db, turno)

    abiertos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == bar_id,
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoVenta.id.desc()).all()
    if not abiertos:
        return {"existe": False, "version": "agua-v3"}
    turno = abiertos[0]
    ids = [item.id for item in abiertos]
    ventas = db.query(modelos.VentaDetalle).filter(
        modelos.VentaDetalle.turno_id.in_(ids)
    ).order_by(modelos.VentaDetalle.id.asc()).all()
    gastos = db.query(modelos.GastoTurno).filter(
        modelos.GastoTurno.turno_id.in_(ids)
    ).all()
    mujeres = db.query(modelos.TurnoMujer).options(
        joinedload(modelos.TurnoMujer.mujer)
    ).filter(
        modelos.TurnoMujer.turno_venta_id.in_(ids),
        modelos.TurnoMujer.estado == "activo",
    ).order_by(modelos.TurnoMujer.hora_entrada.asc()).all()
    inicios = [item.fecha_inicio for item in abiertos if item.fecha_inicio]
    inicio = min(inicios) if inicios else turno.fecha_inicio
    return {
        "existe": True,
        "version": "agua-v3",
        "aviso": aviso,
        "turno_id": turno.id,
        "fecha_inicio": inicio.isoformat() if inicio else None,
        "total_efectivo": sum((item.total_efectivo or 0) for item in abiertos),
        "total_transferencia": sum((item.total_transferencia or 0) for item in abiertos),
        "ventas": [
            {
                "id": v.id,
                "producto_id": v.producto_id,
                "nombre_producto": v.nombre_producto,
                "precio_unitario": v.precio_unitario,
                "cantidad": v.cantidad,
                "subtotal": v.subtotal,
                "metodo_pago": v.metodo_pago,
                "fecha": v.fecha.isoformat() if v.fecha else None,
                "mesero_nombre": v.mesero_nombre,
                "mesero_id": v.mesero_id,
            } for v in ventas
        ],
        "gastos": [
            {"id": g.id, "concepto": g.concepto, "precio": g.precio}
            for g in gastos
        ],
        "turnos_mujeres": _serializar_turnos_mujeres(mujeres)
    }
@router.post("/venta_1x1/agregar_gasto")
def agregar_gasto_turno(payload: dict, db: Session = Depends(get_db)):
    turno = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.id == payload["turno_id"]
    ).first()
    if not turno:
        raise HTTPException(status_code=404, detail="Turno no encontrado")

    if (payload.get("concepto") or "").strip().lower() == "agua":
        raise HTTPException(status_code=400, detail="El agua se calcula sola. No se puede agregar a mano.")
    if _es_concepto_turnos(payload.get("concepto")):
        raise HTTPException(
            status_code=400,
            detail="Los turnos de las mujeres se suman solos. No se pueden agregar a mano."
    )
    if _es_gasto_coronita(payload.get("concepto")):
        raise HTTPException(status_code=400, detail="Las fichas de coronita se suman al pagarle a la mujer.")
    gasto = modelos.GastoTurno(
        turno_id=payload["turno_id"],
        concepto=payload["concepto"],
        precio=payload["precio"]
    )
    db.add(gasto)
    turno.total_gastos = (turno.total_gastos or 0) + payload["precio"]
    db.commit()
    db.refresh(gasto)
    return {"ok": True, "id": gasto.id}
@router.get("/venta_1x1/turno_abierto_bar/{bar_id}")
def obtener_turno_abierto_bar(bar_id: int, db: Session = Depends(get_db)):
    _cerrar_turnos_viejos(db, bar_id)
    turno = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == bar_id,
        modelos.TurnoVenta.estado == "abierto"
    ).order_by(modelos.TurnoVenta.id.desc()).first()

    if not turno:
        return {"existe": False}
    _repartir_piezas_ratos(db, bar_id)
    sincronizar_gasto_turnos_mujeres(db, turno)
    sincronizar_gasto_shows(db, turno)
    sincronizar_gasto_coronitas(db, turno)
    sincronizar_gasto_trago(db, turno)
    db.expire(turno)
    db.refresh(turno)

    ids = _ids_turnos_abiertos(db, turno.id)
    ventas_noche = db.query(modelos.VentaDetalle).filter(
        modelos.VentaDetalle.turno_id.in_(ids)
    ).order_by(modelos.VentaDetalle.id.asc()).all()
    gastos_noche = db.query(modelos.GastoTurno).filter(
        modelos.GastoTurno.turno_id.in_(ids)
    ).all()
    mujeres_noche = db.query(modelos.TurnoMujer).options(
        joinedload(modelos.TurnoMujer.mujer)
    ).filter(
        modelos.TurnoMujer.turno_venta_id.in_(ids),
        modelos.TurnoMujer.estado == "activo",
    ).order_by(modelos.TurnoMujer.hora_entrada.asc()).all()
    abiertos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.id.in_(ids)
    ).all()

    ventas_con_imagen = []
    for v in ventas_noche:
        producto = db.query(modelos.Producto).filter(modelos.Producto.id == v.producto_id).first()
        ventas_con_imagen.append({
            "id": v.id,
            "producto_id": v.producto_id,
            "nombre_producto": v.nombre_producto,
            "cantidad": v.cantidad,
            "subtotal": v.subtotal,
            "metodo_pago": v.metodo_pago,
            "precio_unitario": v.precio_unitario,
            "imagen": producto.imagen if producto else None,
            "fecha": v.fecha.isoformat() if v.fecha else None,
            "mesero_nombre": v.mesero_nombre,
            "mesero_id": v.mesero_id,
        })

    return {
        "existe": True,
        "turno_id": turno.id,
        "administrador_id": turno.administrador_id,
        "fecha_inicio": turno.fecha_inicio.isoformat() if turno.fecha_inicio else None,
        "total_efectivo": sum((item.total_efectivo or 0) for item in abiertos),
        "total_transferencia": sum((item.total_transferencia or 0) for item in abiertos),
        "total_ingresos": sum((item.total_ingresos or 0) for item in abiertos),
        "total_gastos": sum((item.total_gastos or 0) for item in abiertos),
        "ventas": ventas_con_imagen,
        "gastos": [
            {"id": g.id, "concepto": g.concepto, "precio": g.precio}
            for g in gastos_noche
        ],
        "turnos_mujeres": _serializar_turnos_mujeres(mujeres_noche)
    }
@router.get("/venta_1x1/turnos_cerrados/{bar_id}")
def obtener_turnos_cerrados(bar_id: int, db: Session = Depends(get_db)):
    turnos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == bar_id,
        modelos.TurnoVenta.estado == "cerrado"
    ).order_by(modelos.TurnoVenta.fecha_fin.desc()).all()

    resultado = []
    for t in turnos:
        ventas_detalle = []
        for v in t.ventas:
            producto = db.query(modelos.Producto).filter(modelos.Producto.id == v.producto_id).first()
            ventas_detalle.append({
                "nombre": v.nombre_producto,
                "cantidad": v.cantidad,
                "subtotal": v.subtotal,
                "precio_unitario": v.precio_unitario,
                "metodo_pago": v.metodo_pago,
                "imagen": producto.imagen if producto else None,
                "fecha": v.fecha.isoformat() if v.fecha else None,
                "mesero_nombre": v.mesero_nombre,
                "mesero_id": v.mesero_id,
            })

        resultado.append({
            "id": t.id,
            "fecha_inicio": t.fecha_inicio.isoformat() if t.fecha_inicio else None,
            "fecha_fin": t.fecha_fin.isoformat() if t.fecha_fin else None,
            "total_ingresos": t.total_ingresos or 0,
            "total_efectivo": t.total_efectivo or 0,
            "total_transferencia": t.total_transferencia or 0,
            "total_gastos": t.total_gastos or 0,
            "total_neto": t.total_neto or 0,
            "ventas": ventas_detalle,
            "gastos": [
                {"concepto": g.concepto, "precio": g.precio}
                for g in t.gastos
            ],
            "turnos_mujeres": _serializar_turnos_mujeres(
                turnos_mujeres_de(db, t.id, solo_activos=False)
            ),
            "resumen_mujeres": resumen_mujeres_de(db, t.id, noche_completa=False),
        })

    return resultado


@router.delete("/venta_1x1/quitar_gasto/{gasto_id}")
def quitar_gasto_turno(gasto_id: int, db: Session = Depends(get_db)):
    gasto = db.query(modelos.GastoTurno).filter(modelos.GastoTurno.id == gasto_id).first()
    if not gasto:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")

    if (gasto.concepto or "").strip().lower() == "agua":
        raise HTTPException(status_code=400, detail="El gasto Agua no se puede eliminar")
    if (gasto.concepto or "").strip().lower() == "shows":
        raise HTTPException(status_code=400, detail="El gasto Shows no se puede eliminar.")
    if _es_gasto_coronita(gasto.concepto):
        raise HTTPException(status_code=400, detail="El gasto de fichas de coronita no se puede eliminar.")
    if _es_gasto_trago(gasto.concepto):
        raise HTTPException(status_code=400, detail="El gasto Fichas de trago no se puede eliminar.")
    if _es_concepto_turnos(gasto.concepto):
        raise HTTPException(
            status_code=400,
            detail="El gasto Turnos se borra solo cuando se barra a la mujer.")
    
    turno = gasto.turno
    if turno:
        turno.total_gastos = max(0, (turno.total_gastos or 0) - gasto.precio)

    db.delete(gasto)
    db.commit()
    return {"ok": True}


# ====================== MESEROS ======================

@router.get("/venta_1x1/meseros/{administrador_id}")
def listar_meseros(administrador_id: int, db: Session = Depends(get_db)):
    meseros = db.query(modelos.Mesero).filter(
        modelos.Mesero.administrador_id == administrador_id,
        modelos.Mesero.activo == True
    ).order_by(modelos.Mesero.nombre).all()
    return [{"id": m.id, "nombre": m.nombre} for m in meseros]


@router.post("/venta_1x1/meseros")
def crear_mesero(payload: dict, db: Session = Depends(get_db)):
    nombre = (payload.get("nombre") or "").strip()
    if not nombre:
        raise HTTPException(status_code=400, detail="El nombre es obligatorio")
    if len(nombre) > 100:
        raise HTTPException(status_code=400, detail="Nombre demasiado largo")

    mesero = modelos.Mesero(
        administrador_id=payload["administrador_id"],
        nombre=nombre
    )
    db.add(mesero)
    db.commit()
    db.refresh(mesero)
    return {"id": mesero.id, "nombre": mesero.nombre}


@router.delete("/venta_1x1/meseros/{mesero_id}")
def eliminar_mesero(mesero_id: int, db: Session = Depends(get_db)):
    mesero = db.query(modelos.Mesero).filter(modelos.Mesero.id == mesero_id).first()
    if not mesero:
        raise HTTPException(status_code=404, detail="Mesero no encontrado")
    mesero.activo = False  # soft delete
    db.commit()
    return {"ok": True}

# ====================== TURNOS MUJERES ======================
# ====================== TURNOS MUJERES ======================
@router.post("/turnos_mujeres/crear")
def crear_turno_mujer(payload: dict, db: Session = Depends(get_db)):
    mujer_id = payload.get("mujer_id")
    bar_id = payload.get("bar_id")
    administrador_id = payload.get("administrador_id")

    if not mujer_id or not bar_id or not administrador_id:
        raise HTTPException(status_code=400, detail="Faltan datos obligatorios")

    _cerrar_turnos_viejos(db, bar_id)

    mujer = db.query(modelos.Mujer).filter(modelos.Mujer.id == mujer_id).first()
    if not mujer:
        raise HTTPException(status_code=404, detail="Mujer no encontrada")

    ya = db.query(modelos.TurnoMujer).join(modelos.TurnoVenta).filter(
        modelos.TurnoMujer.mujer_id == mujer_id,
        modelos.TurnoMujer.bar_id == bar_id,
        modelos.TurnoMujer.estado.in_(["activo", "pagado"]),
        modelos.TurnoVenta.estado == "abierto",
    ).first()
    if ya:
        raise HTTPException(status_code=400, detail="Esa mujer ya está en este turno")

    turno_venta = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == bar_id,
        modelos.TurnoVenta.estado == "abierto"
    ).order_by(modelos.TurnoVenta.id.desc()).first()

    if not turno_venta:
        turno_venta = modelos.TurnoVenta(
            bar_id=bar_id,
            administrador_id=administrador_id,
            fecha_inicio=datetime.now(COLOMBIA_TZ),
            estado="abierto"
        )
        db.add(turno_venta)
        db.commit()
        db.refresh(turno_venta)

    valor = valor_turno_por_hora()
    nuevo_turno = modelos.TurnoMujer(
        mujer_id=mujer_id,
        turno_venta_id=turno_venta.id,
        bar_id=bar_id,
        administrador_id=administrador_id,
        hora_entrada=datetime.now(COLOMBIA_TZ),
        valor_turno=valor,
        estado="activo"
    )
    db.add(nuevo_turno)
    db.flush()
    sincronizar_gasto_turnos_mujeres(db, turno_venta)

    return {
        "ok": True,
        "turno_mujer_id": nuevo_turno.id,
        "turno_venta_id": turno_venta.id,
        "valor_turno": valor,
        "turnos": _serializar_turnos_mujeres(
            turnos_mujeres_de(db, turno_venta.id, solo_activos=True)
        )
    }
@router.get("/turnos_mujeres/activos/{bar_id}")
def obtener_turnos_mujeres_activos(bar_id: int, db: Session = Depends(get_db)):
    _cerrar_turnos_viejos(db, bar_id)
    turnos = db.query(modelos.TurnoMujer).options(
        joinedload(modelos.TurnoMujer.mujer)
    ).join(modelos.TurnoVenta).filter(
        modelos.TurnoMujer.bar_id == bar_id,
        modelos.TurnoMujer.estado == "activo",
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoMujer.hora_entrada.asc()).all()
    return _serializar_turnos_mujeres(turnos)

@router.post("/turnos_mujeres/barrar/{turno_mujer_id}")
def barrar_turno_mujer(turno_mujer_id: int, db: Session = Depends(get_db)):
    turno_mujer = db.query(modelos.TurnoMujer).filter(
        modelos.TurnoMujer.id == turno_mujer_id
    ).first()
    if not turno_mujer:
        raise HTTPException(status_code=404, detail="Turno no encontrado")
    if turno_mujer.estado != "activo":
        raise HTTPException(status_code=400, detail="Ese turno ya no está activo")

    turno_mujer.estado = "cancelado"
    turno_mujer.hora_salida = datetime.now(COLOMBIA_TZ)

    turno_venta = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.id == turno_mujer.turno_venta_id
    ).first()
    if turno_venta:
        sincronizar_gasto_turnos_mujeres(db, turno_venta)

    db.commit()

    return {
        "ok": True,
        "turnos": _serializar_turnos_mujeres(
            turnos_mujeres_de(db, turno_mujer.turno_venta_id, solo_activos=True)
        )
    }
@router.get("/turnos_mujeres/pagadas/{bar_id}")
def obtener_turnos_mujeres_pagadas(bar_id: int, db: Session = Depends(get_db)):
    _cerrar_turnos_viejos(db, bar_id)
    turnos = db.query(modelos.TurnoMujer).options(
        joinedload(modelos.TurnoMujer.mujer)
    ).join(modelos.TurnoVenta).filter(
        modelos.TurnoMujer.bar_id == bar_id,
        modelos.TurnoMujer.estado == "pagado",
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoMujer.hora_salida.desc()).all()
    return _serializar_turnos_mujeres(turnos)
VALOR_SHOW = 20000.0

def _es_media_o_botella(nombre):
    n = (nombre or "").strip().lower()
    return "media" in n or "botella" in n

def _ids_turnos_abiertos(db, turno_id):
    turno = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == turno_id).first()
    if not turno:
        return [turno_id]
    turnos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == turno.bar_id,
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoVenta.id.desc()).all()
    return [t.id for t in turnos] or [turno_id]

def _ventas_de(db, turno_ids):
    return db.query(modelos.VentaDetalle).filter(
        modelos.VentaDetalle.turno_id.in_(turno_ids)
    ).all()
def _cuenta_fichas_venta(db, venta):
    producto = db.query(modelos.Producto).filter(modelos.Producto.id == venta.producto_id).first()
    nombre_real = producto.nombre if producto else venta.nombre_producto
    if _es_coronita(venta.nombre_producto) or _es_coronita(nombre_real):
        return 0
    if _es_media_o_botella(venta.nombre_producto) or _es_media_o_botella(nombre_real):
        return venta.cantidad or 0
    return 0

def fichas_generadas_turno(db, turno_id):
    return sum(_cuenta_fichas_venta(db, v) for v in _ventas_de(db, [turno_id]))

def fichas_asignadas_turno(db, turno_id):
    return db.query(modelos.FichaShow).filter(
        modelos.FichaShow.turno_venta_id == turno_id,
        modelos.FichaShow.asignada == True
    ).count()

def fichas_generadas(db, turno_id):
    ids = _ids_turnos_abiertos(db, turno_id)
    total = sum(_cuenta_fichas_venta(db, v) for v in _ventas_de(db, ids))
    print("FICHAS turno", turno_id, "turnos", ids, "total", total)
    return total

def fichas_asignadas(db, turno_id):
    ids = _ids_turnos_abiertos(db, turno_id)
    return db.query(modelos.FichaShow).filter(
        modelos.FichaShow.turno_venta_id.in_(ids),
        modelos.FichaShow.asignada == True
    ).count()

def fichas_disponibles(db, turno_id):
    return max(0, fichas_generadas(db, turno_id) - fichas_asignadas(db, turno_id))

def turno_con_ficha_libre(db, turno_id):
    for tid in _ids_turnos_abiertos(db, turno_id):
        if fichas_generadas_turno(db, tid) > fichas_asignadas_turno(db, tid):
            return tid
    return turno_id

def sincronizar_gasto_shows(db, turno):
    ids = _ids_turnos_abiertos(db, turno.id)
    total = sum(fichas_asignadas_turno(db, tid) for tid in ids) * VALOR_SHOW

    for tid in ids:
        if tid == turno.id:
            continue
        otro = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == tid).first()
        for g in db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id == tid).all():
            if (g.concepto or "").strip().lower() == "shows":
                if otro:
                    otro.total_gastos = max(0, (otro.total_gastos or 0) - float(g.precio or 0))
                db.delete(g)

    gastos = db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id == turno.id).all()
    gasto = next((g for g in gastos if (g.concepto or "").strip().lower() == "shows"), None)
    anterior = float(gasto.precio or 0) if gasto else 0.0

    if total <= 0:
        if gasto:
            db.delete(gasto)
            turno.total_gastos = max(0, (turno.total_gastos or 0) - anterior)
        db.commit()
        return None

    if not gasto:
        gasto = modelos.GastoTurno(turno_id=turno.id, concepto="Shows", precio=total)
        db.add(gasto)
    else:
        gasto.concepto = "Shows"
        gasto.precio = total
    turno.total_gastos = (turno.total_gastos or 0) - anterior + total
    db.commit()
    return gasto
@router.get("/shows/disponibles/{turno_venta_id}")
def obtener_shows_disponibles(turno_venta_id: int, db: Session = Depends(get_db)):
    ids = _ids_turnos_abiertos(db, turno_venta_id)
    ventas = _ventas_de(db, ids)

    filas = db.query(modelos.FichaShow).filter(
        modelos.FichaShow.turno_venta_id.in_(ids),
        modelos.FichaShow.asignada == True
    ).all()
    conteo = {}
    for f in filas:
        conteo[f.mujer_id] = conteo.get(f.mujer_id, 0) + 1
    por_mujer = [
        {"mujer_id": mid, "cantidad": cant, "total": cant * VALOR_SHOW}
        for mid, cant in conteo.items()
    ]

    return {
        "generadas": fichas_generadas(db, turno_venta_id),
        "asignadas": fichas_asignadas(db, turno_venta_id),
        "disponibles": fichas_disponibles(db, turno_venta_id),
        "valor_unitario": VALOR_SHOW,
        "nombres": [v.nombre_producto for v in ventas],
        "por_mujer": por_mujer,
    }
@router.post("/shows/asignar")
def asignar_ficha_show(payload: dict, db: Session = Depends(get_db)):
    turno_id = payload.get("turno_venta_id")
    mujer_id = payload.get("mujer_id")
    if not turno_id or not mujer_id:
        raise HTTPException(status_code=400, detail="Faltan datos")

    if fichas_disponibles(db, turno_id) <= 0:
        raise HTTPException(status_code=400, detail="No hay fichas de show disponibles")

    turno_real = turno_con_ficha_libre(db, turno_id)
    ficha = modelos.FichaShow(
        turno_venta_id=turno_real,
        bar_id=payload.get("bar_id"),
        mujer_id=mujer_id,
        valor=VALOR_SHOW,
        asignada=True,
        hora_asignacion=datetime.now(COLOMBIA_TZ)
    )
    db.add(ficha)
    db.flush()

    ids = _ids_turnos_abiertos(db, turno_id)
    turno = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == ids[0]).first()
    if turno:
        sincronizar_gasto_shows(db, turno)
        sincronizar_gasto_coronitas(db, turno)

    total_mujer = db.query(modelos.FichaShow).filter(
        modelos.FichaShow.turno_venta_id.in_(ids),
        modelos.FichaShow.mujer_id == mujer_id,
        modelos.FichaShow.asignada == True
    ).count()

    return {
        "ok": True,
        "fichas_mujer": total_mujer,
        "total_mujer": total_mujer * VALOR_SHOW,
        "disponibles": fichas_disponibles(db, turno_id)
    }


VALOR_CORONITA = 5000.0

def _es_coronita(nombre):
    import unicodedata
    texto = unicodedata.normalize("NFD", (nombre or "").strip().lower())
    n = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return "coronita" in n

def _es_gasto_coronita(concepto):
    return (concepto or "").strip().lower().startswith("fichas de coronita")

def _cuenta_coronitas_venta(db, venta):
    producto = db.query(modelos.Producto).filter(modelos.Producto.id == venta.producto_id).first()
    nombre_real = producto.nombre if producto else venta.nombre_producto
    if _es_coronita(venta.nombre_producto) or _es_coronita(nombre_real):
        return venta.cantidad or 0
    return 0

def coronitas_generadas_turno(db, turno_id):
    return sum(_cuenta_coronitas_venta(db, v) for v in _ventas_de(db, [turno_id]))

def coronitas_asignadas_turno(db, turno_id):
    return db.query(modelos.FichaCoronita).filter(
        modelos.FichaCoronita.turno_venta_id == turno_id
    ).count()

def coronitas_generadas(db, turno_id):
    ids = _ids_turnos_abiertos(db, turno_id)
    return sum(_cuenta_coronitas_venta(db, v) for v in _ventas_de(db, ids))

def coronitas_asignadas(db, turno_id):
    ids = _ids_turnos_abiertos(db, turno_id)
    return db.query(modelos.FichaCoronita).filter(
        modelos.FichaCoronita.turno_venta_id.in_(ids)
    ).count()

def coronitas_disponibles(db, turno_id):
    return max(0, coronitas_generadas(db, turno_id) - coronitas_asignadas(db, turno_id))

def turno_con_coronita_libre(db, turno_id):
    for tid in _ids_turnos_abiertos(db, turno_id):
        if coronitas_generadas_turno(db, tid) > coronitas_asignadas_turno(db, tid):
            return tid
    return turno_id

def sincronizar_gasto_coronitas(db, turno):
    ids = _ids_turnos_abiertos(db, turno.id)
    cantidad = sum(coronitas_asignadas_turno(db, tid) for tid in ids)
    total = cantidad * VALOR_CORONITA

    for tid in ids:
        if tid == turno.id:
            continue
        otro = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == tid).first()
        for g in db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id == tid).all():
            if _es_gasto_coronita(g.concepto):
                if otro:
                    otro.total_gastos = max(0, (otro.total_gastos or 0) - float(g.precio or 0))
                db.delete(g)

    gastos = db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id == turno.id).all()
    gasto = next((g for g in gastos if _es_gasto_coronita(g.concepto)), None)
    anterior = float(gasto.precio or 0) if gasto else 0.0

    if total <= 0:
        if gasto:
            db.delete(gasto)
            turno.total_gastos = max(0, (turno.total_gastos or 0) - anterior)
        db.commit()
        return None

    nombre = f"Fichas de coronita x{cantidad}"
    if not gasto:
        gasto = modelos.GastoTurno(turno_id=turno.id, concepto=nombre, precio=total)
        db.add(gasto)
    else:
        gasto.concepto = nombre
        gasto.precio = total
    turno.total_gastos = (turno.total_gastos or 0) - anterior + total
    db.commit()
    return gasto

@router.get("/coronitas/disponibles/{turno_venta_id}")
def obtener_coronitas_disponibles(turno_venta_id: int, db: Session = Depends(get_db)):
    ids = _ids_turnos_abiertos(db, turno_venta_id)
    ventas = _ventas_de(db, ids)
    de_corona = [v for v in ventas if _cuenta_coronitas_venta(db, v) > 0]
    generadas = sum(_cuenta_coronitas_venta(db, v) for v in ventas)
    print(
        "CORONITAS turno", turno_venta_id,
        "turnos", ids,
        "vendidas", generadas,
        "nombres", [v.nombre_producto for v in ventas],
    )
    filas = db.query(modelos.FichaCoronita).filter(
        modelos.FichaCoronita.turno_venta_id.in_(ids)
    ).all()
    conteo = {}
    for f in filas:
        conteo[f.mujer_id] = conteo.get(f.mujer_id, 0) + 1
    por_mujer = [
        {"mujer_id": mid, "cantidad": cant, "total": cant * VALOR_CORONITA}
        for mid, cant in conteo.items()
    ]
    asignadas = sum(conteo.values())
    return {
        "generadas": generadas,
        "asignadas": asignadas,
        "disponibles": max(0, generadas - asignadas),
        "valor_unitario": VALOR_CORONITA,
        "nombres": [v.nombre_producto for v in de_corona],
        "ventas_vistas": [v.nombre_producto for v in ventas],
        "por_mujer": por_mujer,
    }
@router.post("/coronitas/pagar")
def pagar_coronitas(payload: dict, db: Session = Depends(get_db)):
    turno_id = payload.get("turno_venta_id")
    mujer_id = payload.get("mujer_id")
    cantidad = int(payload.get("cantidad") or 0)
    valor_trago = float(payload.get("valor_trago") or 0)
    if not turno_id or not mujer_id:
        raise HTTPException(status_code=400, detail="Faltan datos")
    if cantidad < 0:
        raise HTTPException(status_code=400, detail="La cantidad no puede ser negativa")
    if cantidad > coronitas_disponibles(db, turno_id):
        raise HTTPException(status_code=400, detail="No hay tantas fichas de coronita disponibles")
    if valor_trago < 0:
        raise HTTPException(status_code=400, detail="El valor de fichas de trago no puede ser negativo")
    if valor_trago > trago_disponible(db, turno_id) + 0.01:
        raise HTTPException(status_code=400, detail="El valor de fichas de trago es mayor a lo vendido")

    for _ in range(cantidad):
        turno_real = turno_con_coronita_libre(db, turno_id)
        db.add(modelos.FichaCoronita(
            turno_venta_id=turno_real,
            bar_id=payload.get("bar_id"),
            mujer_id=mujer_id,
            valor=VALOR_CORONITA,
            hora=datetime.now(COLOMBIA_TZ)
        ))
        db.flush()

    if valor_trago > 0:
        db.add(modelos.FichaTrago(
            turno_venta_id=turno_con_trago_libre(db, turno_id),
            bar_id=payload.get("bar_id"),
            mujer_id=mujer_id,
            valor=valor_trago,
            hora=datetime.now(COLOMBIA_TZ)
        ))
        db.flush()

    ids = _ids_turnos_abiertos(db, turno_id)
    turno = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == ids[0]).first()
    if turno:
        sincronizar_gasto_coronitas(db, turno)
        sincronizar_gasto_trago(db, turno)

    total_mujer = db.query(modelos.FichaCoronita).filter(
        modelos.FichaCoronita.turno_venta_id.in_(ids),
        modelos.FichaCoronita.mujer_id == mujer_id
    ).count()
    shows_mujer = db.query(modelos.FichaShow).filter(
        modelos.FichaShow.turno_venta_id.in_(ids),
        modelos.FichaShow.mujer_id == mujer_id,
        modelos.FichaShow.asignada == True
    ).count()
    filas_trago = db.query(modelos.FichaTrago).filter(
        modelos.FichaTrago.turno_venta_id.in_(ids),
        modelos.FichaTrago.mujer_id == mujer_id
    ).all()
    turno_mujer = db.query(modelos.TurnoMujer).filter(
        modelos.TurnoMujer.mujer_id == mujer_id,
        modelos.TurnoMujer.turno_venta_id.in_(ids),
        modelos.TurnoMujer.estado == "activo"
    ).first()
    valor_turno = float(turno_mujer.valor_turno or 0) if turno_mujer else 0
    total_shows = shows_mujer * VALOR_SHOW
    total_corona = total_mujer * VALOR_CORONITA
    total_trago = sum(float(f.valor or 0) for f in filas_trago)

    turno_mujer_id = payload.get("turno_mujer_id")
    if turno_mujer_id:
        tm = db.query(modelos.TurnoMujer).filter(
            modelos.TurnoMujer.id == int(turno_mujer_id)
        ).first()
        if tm and tm.estado == "activo":
            tm.estado = "pagado"
            tm.hora_salida = datetime.now(COLOMBIA_TZ)
            tv = db.query(modelos.TurnoVenta).filter(
                modelos.TurnoVenta.id == tm.turno_venta_id
            ).first()
            if tv:
                sincronizar_gasto_turnos_mujeres(db, tv)
            else:
                db.commit()

    return {
        "ok": True,
        "fichas_mujer": total_mujer,
        "total_mujer": total_corona,
        "disponibles": coronitas_disponibles(db, turno_id),
        "trago_disponible": trago_disponible(db, turno_id),
        "valor_turno": valor_turno,
        "total_shows": total_shows,
        "total_trago": total_trago,
        "total_entregar": valor_turno + total_shows + total_corona + total_trago
    }
VALOR_MEDIA = 15000.0
VALOR_BOTELLA = 30000.0

def _tipo_trago(nombre):
    n = (nombre or "").strip().lower()
    if "coronita" in n:
        return None
    partes = n.replace("-", " ").replace("/", " ").split()
    if "media" in partes or "medias" in partes:
        return "media"
    if "botella" in partes or "botellas" in partes:
        return "botella"
    return None

def _datos_trago_venta(db, venta):
    producto = db.query(modelos.Producto).filter(modelos.Producto.id == venta.producto_id).first()
    nombre_real = producto.nombre if producto else venta.nombre_producto
    tipo = _tipo_trago(venta.nombre_producto) or _tipo_trago(nombre_real)
    cantidad = venta.cantidad or 0
    if tipo == "media":
        return tipo, cantidad, cantidad * VALOR_MEDIA
    if tipo == "botella":
        return tipo, cantidad, cantidad * VALOR_BOTELLA
    return None, 0, 0.0

def _es_gasto_trago(concepto):
    return (concepto or "").strip().lower().startswith("fichas de trago")

def trago_generado_turno(db, turno_id):
    return sum(_datos_trago_venta(db, v)[2] for v in _ventas_de(db, [turno_id]))

def trago_asignado_turno(db, turno_id):
    filas = db.query(modelos.FichaTrago).filter(
        modelos.FichaTrago.turno_venta_id == turno_id
    ).all()
    return sum(float(f.valor or 0) for f in filas)

def trago_generado(db, turno_id):
    ids = _ids_turnos_abiertos(db, turno_id)
    return sum(_datos_trago_venta(db, v)[2] for v in _ventas_de(db, ids))

def trago_asignado(db, turno_id):
    ids = _ids_turnos_abiertos(db, turno_id)
    filas = db.query(modelos.FichaTrago).filter(
        modelos.FichaTrago.turno_venta_id.in_(ids)
    ).all()
    return sum(float(f.valor or 0) for f in filas)

def trago_disponible(db, turno_id):
    return max(0, trago_generado(db, turno_id) - trago_asignado(db, turno_id))

def turno_con_trago_libre(db, turno_id):
    for tid in _ids_turnos_abiertos(db, turno_id):
        if trago_generado_turno(db, tid) > trago_asignado_turno(db, tid):
            return tid
    return turno_id

def sincronizar_gasto_trago(db, turno):
    ids = _ids_turnos_abiertos(db, turno.id)
    total = sum(trago_asignado_turno(db, tid) for tid in ids)

    for tid in ids:
        if tid == turno.id:
            continue
        otro = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == tid).first()
        for g in db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id == tid).all():
            if _es_gasto_trago(g.concepto):
                if otro:
                    otro.total_gastos = max(0, (otro.total_gastos or 0) - float(g.precio or 0))
                db.delete(g)

    gastos = db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id == turno.id).all()
    gasto = next((g for g in gastos if _es_gasto_trago(g.concepto)), None)
    anterior = float(gasto.precio or 0) if gasto else 0.0

    if total <= 0:
        if gasto:
            db.delete(gasto)
            turno.total_gastos = max(0, (turno.total_gastos or 0) - anterior)
        db.commit()
        return None

    if not gasto:
        gasto = modelos.GastoTurno(turno_id=turno.id, concepto="Fichas de trago", precio=total)
        db.add(gasto)
    else:
        gasto.concepto = "Fichas de trago"
        gasto.precio = total
    turno.total_gastos = (turno.total_gastos or 0) - anterior + total
    db.commit()
    return gasto

@router.get("/trago/disponibles/{turno_venta_id}")
def obtener_trago_disponible(turno_venta_id: int, db: Session = Depends(get_db)):
    ids = _ids_turnos_abiertos(db, turno_venta_id)
    medias = 0
    botellas = 0
    for venta in _ventas_de(db, ids):
        tipo, cantidad, _valor = _datos_trago_venta(db, venta)
        if tipo == "media":
            medias += cantidad
        elif tipo == "botella":
            botellas += cantidad

    filas = db.query(modelos.FichaTrago).filter(
        modelos.FichaTrago.turno_venta_id.in_(ids)
    ).all()
    conteo = {}
    for f in filas:
        conteo[f.mujer_id] = conteo.get(f.mujer_id, 0) + float(f.valor or 0)

    return {
        "generadas": trago_generado(db, turno_venta_id),
        "asignadas": trago_asignado(db, turno_venta_id),
        "disponibles": trago_disponible(db, turno_venta_id),
        "medias": medias,
        "botellas": botellas,
        "por_mujer": [{"mujer_id": mid, "total": total} for mid, total in conteo.items()],
    }


VALOR_PIEZA = 10000.0

def _es_pieza(nombre):
    import unicodedata
    texto = unicodedata.normalize("NFD", (nombre or "").strip().lower())
    n = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    partes = n.replace("-", " ").replace("/", " ").split()
    return "pieza" in partes or "piezas" in partes

def _piezas_por_minutos(minutos):
    minutos = int(minutos or 0)
    if minutos <= 0:
        return 0
    return (minutos + 19) // 20

def _producto_pieza(db, bar_id):
    productos = db.query(modelos.Producto).filter(
        modelos.Producto.bar_id == bar_id,
        modelos.Producto.estado == "activo",
    ).all()
    exacta = next((p for p in productos if (p.nombre or "").strip().lower() == "pieza"), None)
    if exacta:
        return exacta
    return next((p for p in productos if _es_pieza(p.nombre)), None)

def _serializar_rato(r):
    piezas = int(r.piezas or 0)
    texto_pieza = "1 pieza" if piezas == 1 else f"{piezas} piezas"
    return {
        "id": r.id,
        "mujer_id": r.mujer_id,
        "turno_mujer_id": r.turno_mujer_id,
        "turno_venta_id": r.turno_venta_id,
        "minutos": r.minutos,
        "valor": float(r.valor or 0),
        "piezas": piezas,
        "valor_piezas": float(r.valor_piezas or 0),
        "queda": float(r.queda or 0),
        "hora": r.hora.isoformat() if r.hora else None,
        "texto": (
            f"Rato de {r.minutos} minutos. Cobró $ {int(r.valor or 0):,}. "
            f"Se descuenta {texto_pieza}. Quedan $ {int(r.queda or 0):,}."
        ).replace(",", "."),
    }

@router.get("/ratos/turno/{turno_venta_id}")
def obtener_ratos_turno(turno_venta_id: int, db: Session = Depends(get_db)):
    ids = _ids_turnos_abiertos(db, turno_venta_id)
    filas = db.query(modelos.Rato).filter(
        modelos.Rato.turno_venta_id.in_(ids)
    ).order_by(modelos.Rato.id.asc()).all()
    por_mujer = {}
    ratos = []
    for r in filas:
        item = _serializar_rato(r)
        ratos.append(item)
        acum = por_mujer.setdefault(r.mujer_id, {
            "mujer_id": r.mujer_id,
            "cantidad": 0,
            "piezas": 0,
            "valor_piezas": 0.0,
            "total": 0.0,
            "items": [],
        })
        acum["cantidad"] += 1
        acum["piezas"] += item["piezas"]
        acum["valor_piezas"] += item["valor_piezas"]
        acum["total"] += item["queda"]
        acum["items"].append(item)
    return {"ratos": ratos, "por_mujer": list(por_mujer.values())}
def _cerca(a, b):
    try:
        if a is None or b is None:
            return False
        aa, bb = _momento(a), _momento(b)
        return abs((aa - bb).total_seconds()) <= 120
    except Exception:
        return False


def _meseros_de_la_noche(db, turnos):
    admin_ids = [item.administrador_id for item in turnos if item.administrador_id]
    if not admin_ids:
        return []
    return db.query(modelos.Mesero).filter(
        modelos.Mesero.administrador_id.in_(admin_ids),
        modelos.Mesero.activo == True,
    ).order_by(modelos.Mesero.nombre.asc(), modelos.Mesero.id.asc()).all()


def _repartir_piezas_ratos(db, bar_id):
    """Reparte las piezas de los ratos entre los meseros. No toca la pieza vendida a mano."""
    turnos = db.query(modelos.TurnoVenta).filter(
        modelos.TurnoVenta.bar_id == bar_id,
        modelos.TurnoVenta.estado == "abierto",
    ).order_by(modelos.TurnoVenta.id.desc()).all()
    if not turnos:
        return
    destino = turnos[0]
    ids = [item.id for item in turnos]
    pieza = _producto_pieza(db, bar_id)
    if not pieza:
        return
    ratos = db.query(modelos.Rato).filter(
        modelos.Rato.turno_venta_id.in_(ids)
    ).order_by(modelos.Rato.id.asc()).all()
    meseros = _meseros_de_la_noche(db, turnos)
    ventas = db.query(modelos.VentaDetalle).filter(
        modelos.VentaDetalle.turno_id.in_(ids),
        modelos.VentaDetalle.producto_id == pieza.id,
    ).all()

    def quitar(venta):
        dueno = next((item for item in turnos if item.id == venta.turno_id), None)
        if dueno is not None and (venta.metodo_pago or "") == "efectivo":
            dueno.total_efectivo = max(0, (dueno.total_efectivo or 0) - float(venta.subtotal or 0))
            dueno.total_ingresos = (dueno.total_efectivo or 0) + (dueno.total_transferencia or 0)
        db.delete(venta)

    for venta in list(ventas):
        if (getattr(venta, "origen", None) or "") == "rato":
            quitar(venta)
            continue
        for rato in ratos:
            if int(venta.cantidad or 0) == int(rato.piezas or 0) and _cerca(venta.fecha, rato.hora):
                quitar(venta)
                break
    db.flush()

    por_mesero = {}
    turno_mesero = 0
    for rato in ratos:
        for _ in range(int(rato.piezas or 0)):
            mesero = meseros[turno_mesero % len(meseros)] if meseros else None
            turno_mesero += 1
            llave = mesero.id if mesero else 0
            fila = por_mesero.setdefault(llave, {"mesero": mesero, "cantidad": 0})
            fila["cantidad"] += 1

    for fila in por_mesero.values():
        cant = fila["cantidad"]
        if cant <= 0:
            continue
        mesero = fila["mesero"]
        subtotal = cant * VALOR_PIEZA
        db.add(modelos.VentaDetalle(
            turno_id=destino.id,
            producto_id=pieza.id,
            nombre_producto=pieza.nombre,
            precio_unitario=VALOR_PIEZA,
            cantidad=cant,
            subtotal=subtotal,
            metodo_pago="efectivo",
            mesero_id=mesero.id if mesero else None,
            mesero_nombre=mesero.nombre if mesero else None,
            origen="rato",
        ))
        destino.total_efectivo = (destino.total_efectivo or 0) + subtotal
        destino.total_ingresos = (destino.total_efectivo or 0) + (destino.total_transferencia or 0)
    db.commit()
@router.post("/ratos/crear")
def crear_rato(payload: dict, db: Session = Depends(get_db)):
    turno_id = payload.get("turno_venta_id")
    mujer_id = payload.get("mujer_id")
    bar_id = payload.get("bar_id")
    minutos = int(payload.get("minutos") or 0)
    valor = float(payload.get("valor") or 0)
    if not turno_id or not mujer_id or not bar_id:
        raise HTTPException(status_code=400, detail="Faltan datos")
    if minutos <= 0:
        raise HTTPException(status_code=400, detail="Escribe cuántos minutos dura el rato")
    if valor < 0:
        raise HTTPException(status_code=400, detail="El valor no puede ser negativo")

    turno = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == turno_id).first()
    if not turno or turno.estado != "abierto":
        raise HTTPException(status_code=400, detail="No hay un turno de venta abierto")

    mujer = db.query(modelos.Mujer).filter(modelos.Mujer.id == mujer_id).first()
    if not mujer:
        raise HTTPException(status_code=404, detail="Mujer no encontrada")

    piezas = _piezas_por_minutos(minutos)
    descuento = piezas * VALOR_PIEZA
    pieza = _producto_pieza(db, bar_id)
    if not pieza:
        raise HTTPException(status_code=400, detail="No existe un producto llamado pieza en este bar")
    if (pieza.cantidad or 0) < piezas:
        raise HTTPException(
            status_code=400,
            detail=f"No hay suficientes piezas. Hay {pieza.cantidad or 0} y este rato necesita {piezas}."
        )

    pieza.cantidad = (pieza.cantidad or 0) - piezas
    rato = modelos.Rato(
        turno_venta_id=turno.id,
        turno_mujer_id=payload.get("turno_mujer_id"),
        bar_id=bar_id,
        mujer_id=mujer_id,
        minutos=minutos,
        valor=valor,
        piezas=piezas,
        valor_piezas=descuento,
        queda=valor - descuento,
    )
    db.add(rato)
    db.flush()
    _repartir_piezas_ratos(db, bar_id)
    db.refresh(rato)
    return {"ok": True, "rato": _serializar_rato(rato), "stock_pieza": pieza.cantidad}
def _es_gasto_de_mujer(concepto):
    bajo = (concepto or "").strip().lower()
    return (
        _es_concepto_turnos(concepto)
        or bajo == "shows"
        or _es_gasto_coronita(concepto)
        or _es_gasto_trago(concepto)
    )


def _ids_para_resumen(db, turno, noche_completa):
    if noche_completa is None:
        noche_completa = turno.estado == "abierto"
    if noche_completa and turno.estado == "abierto":
        return _ids_turnos_abiertos(db, turno.id)
    return [turno.id]


def resumen_mujeres_de(db, turno_id, noche_completa=None):
    """Cuenta la noche de las mujeres y cómo quedaría la venta si se descuentan todas las fichas."""
    turno = db.query(modelos.TurnoVenta).filter(modelos.TurnoVenta.id == turno_id).first()
    if not turno:
        raise HTTPException(status_code=404, detail="Turno no encontrado")

    ids = _ids_para_resumen(db, turno, noche_completa)
    ventas = _ventas_de(db, ids)
    venta_total = float(sum(float(v.subtotal or 0) for v in ventas))

    gastos = db.query(modelos.GastoTurno).filter(modelos.GastoTurno.turno_id.in_(ids)).all()
    gastos_otros = float(sum(
        float(g.precio or 0) for g in gastos if not _es_gasto_de_mujer(g.concepto)
    ))

    shows_generadas = int(sum(_cuenta_fichas_venta(db, v) for v in ventas))
    shows_rows = db.query(modelos.FichaShow).filter(
        modelos.FichaShow.turno_venta_id.in_(ids),
        modelos.FichaShow.asignada == True,
    ).all()
    shows_asignadas = len(shows_rows)
    shows_sobraron = max(0, shows_generadas - shows_asignadas)
    shows_descontar = max(shows_generadas, shows_asignadas)

    coronas_generadas = int(sum(_cuenta_coronitas_venta(db, v) for v in ventas))
    coronas_rows = db.query(modelos.FichaCoronita).filter(
        modelos.FichaCoronita.turno_venta_id.in_(ids)
    ).all()
    coronas_asignadas = len(coronas_rows)
    coronas_sobraron = max(0, coronas_generadas - coronas_asignadas)
    coronas_descontar = max(coronas_generadas, coronas_asignadas)

    trago_generado_val = float(sum(_datos_trago_venta(db, v)[2] for v in ventas))
    trago_rows = db.query(modelos.FichaTrago).filter(
        modelos.FichaTrago.turno_venta_id.in_(ids)
    ).all()
    trago_asignado_val = float(sum(float(f.valor or 0) for f in trago_rows))
    trago_sobro = max(0.0, trago_generado_val - trago_asignado_val)
    trago_descontar = max(trago_generado_val, trago_asignado_val)

    ratos_rows = db.query(modelos.Rato).filter(
        modelos.Rato.turno_venta_id.in_(ids)
    ).order_by(modelos.Rato.id.asc()).all()

    mujeres = db.query(modelos.TurnoMujer).options(
        joinedload(modelos.TurnoMujer.mujer)
    ).filter(
        modelos.TurnoMujer.turno_venta_id.in_(ids),
        modelos.TurnoMujer.estado != "cancelado",
    ).order_by(modelos.TurnoMujer.hora_entrada.asc()).all()

    fichas_puestas = set()
    ratos_usados = set()
    personas = []
    for t in mujeres:
        mujer = t.mujer
        if t.mujer_id in fichas_puestas:
            n_shows = 0
            n_coronas = 0
            dinero_trago = 0.0
        else:
            fichas_puestas.add(t.mujer_id)
            n_shows = sum(1 for f in shows_rows if f.mujer_id == t.mujer_id)
            n_coronas = sum(1 for f in coronas_rows if f.mujer_id == t.mujer_id)
            dinero_trago = float(sum(float(f.valor or 0) for f in trago_rows if f.mujer_id == t.mujer_id))

        propios = [r for r in ratos_rows if r.turno_mujer_id == t.id and r.id not in ratos_usados]
        if not propios:
            propios = [
                r for r in ratos_rows
                if r.turno_mujer_id is None and r.mujer_id == t.mujer_id and r.id not in ratos_usados
            ]
        for r in propios:
            ratos_usados.add(r.id)

        ratos = [{
            "minutos": int(r.minutos or 0),
            "valor": float(r.valor or 0),
            "piezas": int(r.piezas or 0),
            "valor_piezas": float(r.valor_piezas or 0),
            "queda": float(r.queda or 0),
        } for r in propios]
        ratos_total = float(sum(item["queda"] for item in ratos))
        valor_turno = float(t.valor_turno or 0)
        dinero_shows = n_shows * VALOR_SHOW
        dinero_coronas = n_coronas * VALOR_CORONITA
        personas.append({
            "id": t.id,
            "nombre": mujer.nombre if mujer and mujer.nombre else "Sin nombre",
            "estado": t.estado,
            "pagada": t.estado == "pagado",
            "hora_entrada": t.hora_entrada.isoformat() if t.hora_entrada else None,
            "hora_salida": t.hora_salida.isoformat() if t.hora_salida else None,
            "valor_turno": valor_turno,
            "shows": n_shows,
            "shows_dinero": dinero_shows,
            "coronitas": n_coronas,
            "coronitas_dinero": dinero_coronas,
            "trago": dinero_trago,
            "ratos": ratos,
            "ratos_total": ratos_total,
            "cuenta": valor_turno + dinero_shows + ratos_total,
            "total": valor_turno + dinero_shows + ratos_total + dinero_coronas + dinero_trago,
        })

    turnos_total = float(sum(float(t.valor_turno or 0) for t in mujeres))
    ratos_total = float(sum(float(r.queda or 0) for r in ratos_rows))
    dinero_shows_descontar = shows_descontar * VALOR_SHOW
    dinero_coronas_descontar = coronas_descontar * VALOR_CORONITA
    quedaria = (
        venta_total
        - gastos_otros
        - turnos_total
        - dinero_shows_descontar
        - dinero_coronas_descontar
        - trago_descontar
    )

    return {
        "turno_id": turno.id,
        "mujeres": len(mujeres),
        "pagadas": sum(1 for t in mujeres if t.estado == "pagado"),
        "sin_pagar": sum(1 for t in mujeres if t.estado == "activo"),
        "venta": venta_total,
        "gastos_otros": gastos_otros,
        "turnos_total": turnos_total,
        "ratos_total": ratos_total,
        "quedaria": quedaria,
        "shows": {
            "generadas": shows_generadas,
            "asignadas": shows_asignadas,
            "sobraron": shows_sobraron,
            "descontar": shows_descontar,
            "valor_unitario": VALOR_SHOW,
            "dinero_asignado": shows_asignadas * VALOR_SHOW,
            "dinero_sobro": shows_sobraron * VALOR_SHOW,
            "dinero_descontar": dinero_shows_descontar,
        },
        "coronitas": {
            "generadas": coronas_generadas,
            "asignadas": coronas_asignadas,
            "sobraron": coronas_sobraron,
            "descontar": coronas_descontar,
            "valor_unitario": VALOR_CORONITA,
            "dinero_asignado": coronas_asignadas * VALOR_CORONITA,
            "dinero_sobro": coronas_sobraron * VALOR_CORONITA,
            "dinero_descontar": dinero_coronas_descontar,
        },
        "trago": {
            "generado": trago_generado_val,
            "asignado": trago_asignado_val,
            "sobro": trago_sobro,
            "descontar": trago_descontar,
        },
        "total_sobro": (shows_sobraron * VALOR_SHOW) + (coronas_sobraron * VALOR_CORONITA) + trago_sobro,
        "personas": personas,
    }


@router.get("/venta_1x1/resumen_mujeres/{turno_id}")
def obtener_resumen_mujeres(turno_id: int, db: Session = Depends(get_db)):
    return resumen_mujeres_de(db, turno_id)