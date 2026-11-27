import re 
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator, ConfigDict
from typing import Literal, Optional
from datetime import datetime, date
from constantes import ARTICULACIONES_VALIDAS, ARTICULACIONES_SIN_LADO, LADOS_VALIDOS

Rol = Literal["paciente", "medico", "admin"]

EstadoCita = Literal["programada", "completada", "cancelada"]

MENSAJE_ZONA_HORARIA = "debe incluir zona horaria, ej: 2026-11-10T10:00:00-03:00"

Sexo = Literal["femenino", "masculino", "otro", "prefiero_no_decir"]

class DatosPerfil(BaseModel):
    """Datos personales opcionales. Los usa el registro y la edición del perfil."""
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[Sexo] = None
    telefono: Optional[str] = None

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, valor):
        if valor is None:
            return None
        limpio = valor.replace(" ", "").replace("-", "")
        if not re.fullmatch(r"\+?\d{8,15}", limpio):
            raise ValueError("Teléfono inválido. Usa solo números, con o sin + al inicio (ej: +56912345678)")
        return limpio

    @field_validator("fecha_nacimiento")
    @classmethod
    def validar_fecha_nacimiento(cls, valor):
        if valor is None:
            return None
        hoy = date.today()
        if valor > hoy:
            raise ValueError("La fecha de nacimiento no puede ser futura")
        if valor.year < hoy.year - 120:
            raise ValueError("Fecha de nacimiento inválida")
        return valor


class PerfilUpdate(DatosPerfil):
    nombre: Optional[str] = Field(None, min_length=2, max_length=150)


class PerfilResponse(BaseModel):
    id: int
    nombre: str
    email: str
    rol: str
    fecha_nacimiento: Optional[date]
    edad: Optional[int]
    sexo: Optional[str]
    telefono: Optional[str]
    foto_url: Optional[str]

    model_config = ConfigDict(from_attributes=True)


def validar_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("La contraseña es demasiado larga")
    return password


class RegistroPaciente(DatosPerfil):
    nombre: str = Field(min_length=1, max_length=150)
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalizar_email(cls, v):
        return v.lower()

    @field_validator("password")
    @classmethod
    def revisar_password(cls, v):
        return validar_password(v)


class UsuarioCreateAdmin(RegistroPaciente):
    rol: Rol


class UsuarioUpdateAdmin(BaseModel):
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=150)
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    rol: Optional[Rol] = None
    activo: Optional[bool] = None

    @field_validator("email")
    @classmethod
    def normalizar_email(cls, v):
        return v.lower() if v is not None else v

    @field_validator("password")
    @classmethod
    def revisar_password(cls, v):
        return validar_password(v) if v is not None else v


class UsuarioLogin(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalizar_email(cls, v):
        return v.lower()


class UsuarioResponse(BaseModel):
    id: int
    nombre: str
    email: str
    rol: str
    activo: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    rol: str


class SintomaCreate(BaseModel):
    descripcion: str


class SintomaResponse(BaseModel):
    id: int
    descripcion: str

    class Config:
        from_attributes = True


class SintomaDetalle(BaseModel):
    id: int
    descripcion: str
    creado_en: datetime
    cita_id: Optional[int] = None
    articulacion: Optional[str] = None
    lado: Optional[str] = None

    class Config:
        from_attributes = True


class GuiaClinicaDetalle(BaseModel):
    id: int
    titulo: str
    contenido: str
    creado_en: datetime

    class Config:
        from_attributes = True


class DocumentoDetalle(BaseModel):
    id: int
    nombre_archivo: str
    tipo_archivo: Optional[str] = None
    subido_en: datetime

    class Config:
        from_attributes = True


class DocumentoResponse(BaseModel):
    id: int
    nombre_archivo: str
    tipo_archivo: Optional[str] = None
    subido_en: datetime

    class Config:
        from_attributes = True


class MetricaCreate(BaseModel):
    articulacion: str
    lado: Optional[str] = None
    angulo_maximo: float
    angulo_minimo: float

    @model_validator(mode="after")
    def validar_datos(self):
        if self.articulacion not in ARTICULACIONES_VALIDAS:
            raise ValueError(f"Articulacion invalida. Opciones: {ARTICULACIONES_VALIDAS}")

        if self.articulacion in ARTICULACIONES_SIN_LADO:
            if self.lado is not None:
                raise ValueError(f"'{self.articulacion}' no lleva lado")
        else:
            if self.lado not in LADOS_VALIDOS:
                raise ValueError(f"Debes indicar el lado: {LADOS_VALIDOS}")

        if self.angulo_minimo > self.angulo_maximo:
            raise ValueError("angulo_minimo no puede ser mayor que angulo_maximo")
        return self


class MetricaResponse(BaseModel):
    id: int
    articulacion: str
    lado: Optional[str] = None
    angulo_maximo: float
    angulo_minimo: float
    medido_en: datetime

    class Config:
        from_attributes = True


class MetricaResumen(BaseModel):
    articulacion: str
    lado: Optional[str] = None
    angulo_maximo: float
    angulo_minimo: float
    medido_en: datetime


class GuiaClinicaCreate(BaseModel):
    titulo: str
    contenido: str


class GuiaClinicaResponse(BaseModel):
    id: int
    titulo: str

    class Config:
        from_attributes = True


class PacienteTriage(BaseModel):
    usuario_id: int
    nombre: str
    urgencia_sugerida: str


EstadoRevision = Literal["pendiente", "revisado", "confirmado"]


class RevisionMedica(BaseModel):
    estado_revision: EstadoRevision
    diagnostico_seleccionado: Optional[str] = None
    diagnostico_manual: Optional[str] = None
    confirmado_por: Optional[int] = None
    confirmado_por_nombre: Optional[str] = None
    confirmado_en: Optional[datetime] = None


class ResumenPaciente(RevisionMedica):
    prediagnostico_id: int
    cita_id: Optional[int] = None
    resumen_generado: str
    diagnosticos_diferenciales: list
    urgencia_sugerida: str
    revisado_por_medico: bool
    metricas_fisicas: list[MetricaResumen]


class RevisarRequest(BaseModel):
    revisado_por_medico: bool = True
    diagnostico_seleccionado: Optional[str] = Field(None, max_length=300)
    diagnostico_manual: Optional[str] = Field(None, max_length=500)

    @field_validator("diagnostico_seleccionado", "diagnostico_manual")
    @classmethod
    def limpiar_texto(cls, v):
        if v is None:
            return None
        v = v.strip()
        return v or None

    @model_validator(mode="after")
    def validar_decision(self):
        if self.diagnostico_seleccionado and self.diagnostico_manual:
            raise ValueError("Elige un diagnóstico sugerido o escribe uno manual, no ambos")
        if (self.diagnostico_seleccionado or self.diagnostico_manual) and not self.revisado_por_medico:
            raise ValueError("Para confirmar un diagnóstico, revisado_por_medico debe ser true")
        return self


class RevisarResponse(RevisionMedica):
    id: int
    revisado_por_medico: bool


class EjercicioCreate(BaseModel):
    nombre_ejercicio: str
    descripcion: Optional[str] = None
    articulacion: str

    @field_validator("articulacion")
    @classmethod
    def validar_articulacion(cls, v):
        if v not in ARTICULACIONES_VALIDAS:
            raise ValueError(f"Articulacion invalida. Opciones: {ARTICULACIONES_VALIDAS}")
        return v


class EjercicioResponse(BaseModel):
    id: int
    nombre_ejercicio: str
    descripcion: Optional[str] = None
    articulacion: str
    imagen_url: Optional[str] = None

    class Config:
        from_attributes = True


class EjecucionCreate(BaseModel):
    correcto: bool
    comentario: Optional[str] = Field(None, max_length=500)


class EjecucionResponse(BaseModel):
    id: int
    ejercicio_id: int
    cita_id: Optional[int] = None
    correcto: bool
    comentario: Optional[str] = None
    ejecutado_en: datetime

    model_config = ConfigDict(from_attributes=True)


class EjecucionDetalle(EjecucionResponse):
    nombre_ejercicio: Optional[str] = None
    articulacion: Optional[str] = None


class EjercicioAsignacion(BaseModel):
    ejercicio_id: int
    indicaciones: Optional[str] = Field(None, max_length=300)


class AsignarEjerciciosRequest(BaseModel):
    ejercicios: list[EjercicioAsignacion] = Field(max_length=20)

    @model_validator(mode="after")
    def sin_repetidos(self):
        ids = [e.ejercicio_id for e in self.ejercicios]
        if len(ids) != len(set(ids)):
            raise ValueError("Hay ejercicios repetidos en la lista")
        return self


class EjercicioAsignadoResponse(EjercicioResponse):
    indicaciones: Optional[str] = None
    asignado_en: datetime


class AuditoriaLogResponse(BaseModel):
    id: int
    usuario_id: int | None
    rol: str
    accion: str
    usuario_afectado_id: int | None
    detalle: str | None
    ip: str | None
    fecha: datetime

    model_config = ConfigDict(from_attributes=True)


class VerificacionAuditoriaResponse(BaseModel):
    integra: bool
    total_revisados: int
    id_con_error: int | None
    motivo: str | None

    
class PacienteListado(BaseModel):
    id: int
    nombre: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class PreconsultaEstado(BaseModel):
    disponible: bool
    sintomas_registrados: bool
    articulacion: Optional[str]
    lado: Optional[str]
    documentos: int
    evaluaciones: int
    enviada: bool
    enviada_en: Optional[datetime]


class CitaCreate(BaseModel):
    paciente_id: int
    medico_id: Optional[int] = None
    especialidad_id: int
    fecha_hora: datetime
    duracion_minutos: int = Field(30, ge=10, le=180)
    motivo: Optional[str] = Field(None, max_length=500)

    @field_validator("fecha_hora")
    @classmethod
    def validar_zona_horaria(cls, valor):
        if valor.tzinfo is None:
            raise ValueError(f"fecha_hora {MENSAJE_ZONA_HORARIA}")
        return valor


class CitaUpdate(BaseModel):
    fecha_hora: Optional[datetime] = None
    duracion_minutos: Optional[int] = Field(None, ge=10, le=180)
    motivo: Optional[str] = Field(None, max_length=500)
    estado: Optional[EstadoCita] = None

    @field_validator("fecha_hora")
    @classmethod
    def validar_zona_horaria(cls, valor):
        if valor is not None and valor.tzinfo is None:
            raise ValueError(f"fecha_hora {MENSAJE_ZONA_HORARIA}")
        return valor


class CitaResponse(BaseModel):
    id: int
    paciente_id: int
    paciente_nombre: str
    medico_id: int
    medico_nombre: str
    especialidad_id: int
    especialidad_nombre: str
    articulaciones: list[str]
    fecha_hora: datetime
    duracion_minutos: int
    motivo: Optional[str]
    estado: str
    preconsulta: PreconsultaEstado

    model_config = ConfigDict(from_attributes=True)
    
    
class EspecialidadResponse(BaseModel):
    id: int
    nombre: str
    area: str
    articulaciones: list[str]

    model_config = ConfigDict(from_attributes=True)
    
    
class SintomaPreconsultaCreate(SintomaCreate):
    articulacion: Optional[str] = None
    lado: Optional[Literal["izquierdo", "derecho"]] = None


class SintomaPreconsultaResponse(BaseModel):
    id: int
    cita_id: int
    descripcion: str
    articulacion: str
    lado: Optional[str]
    creado_en: datetime

    model_config = ConfigDict(from_attributes=True)


class MetricaPreconsultaCreate(BaseModel):
    angulo_maximo: float = Field(ge=0, le=180)
    angulo_minimo: float = Field(ge=0, le=180)

    @model_validator(mode="after")
    def validar_rango(self):
        if self.angulo_minimo > self.angulo_maximo:
            raise ValueError("angulo_minimo no puede ser mayor que angulo_maximo")
        return self


class PreconsultaEnviadaResponse(BaseModel):
    cita_id: int
    preconsulta_enviada_en: datetime