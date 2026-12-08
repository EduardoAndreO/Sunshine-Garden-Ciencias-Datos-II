-- Sunshine Garden · componente de Ciencia de Datos
-- Tabla donde el proceso mensual (src/puntuar_mes.py) deja el riesgo de ausentismo crónico
-- para que el panel de la directora lo muestre como semáforo.
-- Migración idempotente: se puede ejecutar dos veces sin error (regla del proyecto).

CREATE TABLE IF NOT EXISTS riesgo_ausentismo (
  alumno_ref          text        NOT NULL,             -- id seudónimo del alumno (FK a alumnos en producción)
  anio                smallint    NOT NULL CHECK (anio BETWEEN 2024 AND 2100),
  mes                 smallint    NOT NULL CHECK (mes BETWEEN 2 AND 11), -- mes pronosticado
  probabilidad        numeric(5,4) NOT NULL CHECK (probabilidad BETWEEN 0 AND 1),
  semaforo            text        NOT NULL CHECK (semaforo IN ('Verde','Amarillo','Rojo')),
  motivos             text,
  accion_recomendada  text,
  modelo_version      text        NOT NULL,
  atendido            boolean     NOT NULL DEFAULT false, -- la directora marca si ya contactó a la familia
  generado_en         timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (alumno_ref, anio, mes)
);

CREATE INDEX IF NOT EXISTS ix_riesgo_semaforo ON riesgo_ausentismo (anio, mes, semaforo);

-- Seguridad: solo personal autenticado del centro lee la tabla; nunca el portal de padres.
ALTER TABLE riesgo_ausentismo ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS riesgo_lectura_personal ON riesgo_ausentismo;
CREATE POLICY riesgo_lectura_personal ON riesgo_ausentismo
  FOR SELECT TO authenticated
  USING (coalesce((auth.jwt() -> 'app_metadata' ->> 'rol'), '') IN ('directora', 'docente', 'admin'));
