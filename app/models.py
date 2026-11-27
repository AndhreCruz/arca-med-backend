from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Numeric, Boolean, LargeBinary, Date
from datetime import date, datetime, timezone
from sqlalchemy.sql import func
from database import Base
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from sqlalchemy.orm import relationship, deferred
from cifrado import TextoCifrado, BytesCifrados

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(String(20), nullable=False)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    activo = Column(Boolean, nullable=False, default=True)
    fecha_nacimiento = Column(Date)
    sexo = Column(String(20))
    telefono = Column(TextoCifrado)
    foto = deferred(Column(BytesCifrados))
    foto_version = Column(String(8))

    @property
    def edad(self):
        if self.fecha_nacimiento is None:
            return None
        hoy = date.today()
        cumplio = (hoy.month, hoy.day) >= (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        return hoy.year - self.fecha_nacimiento.year - (0 if cumplio else 1)

    @property
    def foto_url(self):
        if self.foto_version is None:
            return None
        return f"/perfil/foto?v={self.foto_version}"


class Sintoma(Base):
    __tablename__ = "sintomas"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    descripcion = Column(TextoCifrado, nullable=False)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    cita_id = Column(Integer, ForeignKey("citas.id"), unique=True)
    articulacion = Column(String(20))
    lado = Column(String(10))


class Documento(Base):
    __tablename__ = "documentos"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    nombre_archivo = Column(TextoCifrado, nullable=False)
    contenido = deferred(Column(BytesCifrados, nullable=False))
    tipo_archivo = Column(String(50))
    subido_en = Column(DateTime(timezone=True), server_default=func.now())
    cita_id = Column(Integer, ForeignKey("citas.id"))
    

class MetricaFisica(Base):
    __tablename__ = "metricas_fisicas"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    articulacion = Column(String(50), nullable=False)
    angulo_maximo = Column(Numeric(5, 2))
    angulo_minimo = Column(Numeric(5, 2))
    medido_en = Column(DateTime(timezone=True), server_default=func.now())
    lado = Column(String(10))
    cita_id = Column(Integer, ForeignKey("citas.id"))


class GuiaClinica(Base):
    __tablename__ = "guias_clinicas"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(255), nullable=False)
    contenido = Column(Text, nullable=False)
    embedding = Column(Vector(1536))
    creado_en = Column(DateTime(timezone=True), server_default=func.now())


class Prediagnostico(Base):
    __tablename__ = "prediagnosticos"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    resumen_generado = Column(TextoCifrado, nullable=False)
    urgencia_sugerida = Column(String(20))
    diagnosticos_diferenciales = Column(JSONB)
    revisado_por_medico = Column(Boolean, default=False)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    cita_id = Column(Integer, ForeignKey("citas.id"), unique=True)
    diagnostico_seleccionado = Column(TextoCifrado)
    diagnostico_manual = Column(TextoCifrado)
    estado_revision = Column(String(20), nullable=False, default="pendiente")
    confirmado_por = Column(Integer, ForeignKey("usuarios.id"))
    confirmado_en = Column(DateTime(timezone=True))


class EjercicioRecomendado(Base):
    __tablename__ = "ejercicios_recomendados"

    id = Column(Integer, primary_key=True, index=True)
    nombre_ejercicio = Column(String(150), nullable=False)
    descripcion = Column(Text)
    articulacion = Column(String(50))
    imagen_url = Column(String(500))
    imagen = deferred(Column(LargeBinary))
    imagen_tipo = Column(String(50))
    creado_en = Column(DateTime(timezone=True), server_default=func.now())


class EjercicioAsignado(Base):
    __tablename__ = "ejercicios_asignados"

    id = Column(Integer, primary_key=True)
    cita_id = Column(Integer, ForeignKey("citas.id"), nullable=False)
    ejercicio_id = Column(Integer, ForeignKey("ejercicios_recomendados.id"), nullable=False)
    medico_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    indicaciones = Column(TextoCifrado)
    asignado_en = Column(DateTime(timezone=True), server_default=func.now())

    ejercicio = relationship("EjercicioRecomendado")


class EjecucionEjercicio(Base):
    __tablename__ = "ejecuciones_ejercicio"

    id = Column(Integer, primary_key=True, index=True)
    ejercicio_id = Column(Integer, ForeignKey("ejercicios_recomendados.id"))
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    correcto = Column(Boolean)
    comentario = Column(TextoCifrado)
    ejecutado_en = Column(DateTime(timezone=True), server_default=func.now())
    cita_id = Column(Integer, ForeignKey("citas.id"))

    ejercicio = relationship("EjercicioRecomendado")

    @property
    def nombre_ejercicio(self):
        return self.ejercicio.nombre_ejercicio if self.ejercicio else None

    @property
    def articulacion(self):
        return self.ejercicio.articulacion if self.ejercicio else None


class AuditoriaLog(Base):
    __tablename__ = "auditoria_logs"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"))
    rol = Column(String(20), nullable=False)
    accion = Column(String(50), nullable=False)
    usuario_afectado_id = Column(Integer, ForeignKey("usuarios.id"))
    detalle = Column(Text)
    ip = Column(String(45))
    fecha = Column(DateTime(timezone=True), nullable=False)
    hash_anterior = Column(String(64), nullable=False)
    hash = Column(String(64), nullable=False)


class Especialidad(Base):
    __tablename__ = "especialidades"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)
    area = Column(String(20), nullable=False)
    articulaciones = Column(ARRAY(String), nullable=False)


class Cita(Base):
    __tablename__ = "citas"

    id = Column(Integer, primary_key=True, index=True)
    paciente_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    medico_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    fecha_hora = Column(DateTime(timezone=True), nullable=False)
    duracion_minutos = Column(Integer, nullable=False, default=30)
    motivo = Column(Text)
    estado = Column(String(20), nullable=False, default="programada")
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    paciente = relationship("Usuario", foreign_keys=[paciente_id])
    medico = relationship("Usuario", foreign_keys=[medico_id])
    especialidad_id = Column(Integer, ForeignKey("especialidades.id"), nullable=False)
    especialidad = relationship("Especialidad")
    preconsulta_enviada_en = Column(DateTime(timezone=True))
    sintoma = relationship("Sintoma", uselist=False, viewonly=True)
    documentos = relationship("Documento", viewonly=True)
    metricas = relationship("MetricaFisica", viewonly=True)

    @property
    def paciente_nombre(self):
        return self.paciente.nombre

    @property
    def medico_nombre(self):
        return self.medico.nombre
    
    @property
    def especialidad_nombre(self):
        return self.especialidad.nombre

    @property
    def articulaciones(self):
        return self.especialidad.articulaciones
    
    @property
    def preconsulta(self):
        return {
            "disponible": self.estado == "programada" and self.fecha_hora > datetime.now(timezone.utc),
            "sintomas_registrados": self.sintoma is not None,
            "articulacion": self.sintoma.articulacion if self.sintoma else None,
            "lado": self.sintoma.lado if self.sintoma else None,
            "documentos": len(self.documentos),
            "evaluaciones": len(self.metricas),
            "enviada": self.preconsulta_enviada_en is not None,
            "enviada_en": self.preconsulta_enviada_en,
        }