# Guion de la presentación (10-12 min)
Sunshine Garden · Alerta temprana de ausentismo crónico · Ciencia de Datos II

## 1. Sunshine Garden: alerta temprana de ausentismo crónico en prebásica

(30 s) Buenas. Soy Eduardo Orellana y presento mi proyecto final: un componente de ciencia de datos para Sunshine Garden, la plataforma que estoy construyendo para un jardín de prebásica. La idea es simple: al cerrar cada mes, el sistema le dice a la directora qué niños tienen más riesgo de faltar mucho el mes siguiente, y qué hacer con cada uno. Aclaro desde el inicio que todos los datos son sintéticos: no uso información real de niños.

## 2. Sunshine Garden digitaliza un jardín que hoy funciona con libros escritos a mano

(50 s) Sunshine Garden es mi proyecto de Ingeniería de Software II: una aplicación web instalable para un Centro de Educación Prebásica. Hoy todo se lleva en siete libros escritos a mano, y la directora es también la única docente. La plataforma ya está publicada, con base de datos en Supabase, inicio de sesión y módulo de asistencia. Lo que le faltaba era usar esos datos para tomar decisiones, y ahí entra este curso.

## 3. El ausentismo se descubre al cerrar el mes, cuando ya ocurrió

(50 s) En prebásica, faltar mucho en los primeros años se asocia con menor preparación para primer grado. El problema es que en el libro la falta se ve cuando el mes ya terminó. Uso la definición internacional de ausentismo crónico: faltar al diez por ciento o más de los días. Mi pregunta es si, al cierre de cada mes, puedo anticipar quién va a caer en esa situación el mes siguiente. La variable objetivo es binaria y la decisión que habilita es concreta: a quién llamar primero.

## 4. Un proceso de punta a punta, desde la tabla de asistencia hasta el panel de la directora

(45 s) La solución sigue el ciclo completo. Primero, como el jardín real tiene solo 22 alumnos y no puedo publicar datos de menores, generé un dataset sintético con la misma estructura de tablas de la plataforma. Luego un ETL con catorce reglas de limpieza que carga un almacén en estrella. Después el análisis exploratorio, los modelos, y al final la alerta: un semáforo que se guarda en la base de datos y se muestra en un dashboard.

## 5. Los errores de captura se corrigen con reglas que dejan constancia

(45 s) Al dataset le inyecté a propósito errores reales de captura: sexo y grado escritos de varias formas, fechas en otro formato, distancias imposibles, registros en fin de semana y envíos dobles desde el modo sin conexión. Cada una de las catorce reglas registra cuántas filas afecta. Al final quedan 108 mil registros limpios, que se agregan a nivel alumno‑mes: casi cinco mil filas, con un 31 por ciento de casos positivos.

## 6. El historial manda, y la lluvia, la distancia y la zona lo agravan

(60 s) El análisis exploratorio deja tres hallazgos. Uno: el historial es la señal más fuerte; un niño que ya es crónico tiene 49 por ciento de probabilidad de seguirlo, frente a 24 de uno que no. Pero eso también dice que la mitad de los casos del mes siguiente son nuevos. Dos: la ausencia sube en junio, julio y octubre, con la lluvia. Tres: el acceso importa: en bus y en zona rural el riesgo casi se duplica. Ojo: son patrones que puse en la simulación, y los confirmo con el modelo, no los descubro.

## 7. Se valida como se usaría: entrenar con el pasado y probar con un año nunca visto

(60 s) Para no engañarme, validé en el tiempo: ajusté con 2024 contra 2025 y probé una sola vez con 2026. Comparé regresión logística, Random Forest y Gradient Boosting. La regla para elegir la fijé antes de mirar 2026: gana el mejor PR‑AUC y, si hay empate, el más simple. Random Forest y logística empataron, así que despliego la logística: rinde igual y le puedo explicar cada alerta a la directora. Probé primero el umbral F2, pero marcaba casi 80 por ciento de los niños; una lista así no sirve, por eso uso dos umbrales: amarillo y rojo.

## 8. El modelo detecta 80 % de los casos; la regla actual, 51 %

(60 s) Estos son los KPIs en 2026, el año que el modelo nunca vio. La regla de sentido común, alertar solo a quien ya falta mucho, detecta la mitad de los casos. La regresión logística detecta 80 por ciento, con la misma precisión. En PR‑AUC, que es la métrica correcta cuando hay desbalance, pasa de 0.46 a 0.66. No uso la exactitud porque premia predecir la clase mayoritaria. El costo es honesto: más falsas alarmas, pero una falsa alarma aquí es una llamada a una familia, no algo grave.

## 9. Con las mismas llamadas, el modelo llega a 95 niños que aún no faltaban

(55 s) La directora no puede llamar a todos, así que la pregunta útil es: si llamo cada mes a un porcentaje fijo de niños, empezando por los de mayor riesgo, ¿a cuántos casos reales llego? Con una lista del mismo tamaño que la regla actual, el modelo acierta 321 casos frente a 293. Pero lo más valioso es que 95 de esos niños todavía no faltaban: la regla actual nunca los vería porque solo mira el pasado. Y si solo llama al 10 por ciento de mayor riesgo, acierta 82 por ciento de las veces.

## 10. Tres perfiles de ausencia piden tres respuestas distintas

(45 s) Como complemento usé K‑Means sobre el patrón anual de cada alumno. Salen tres perfiles: dos tercios con asistencia regular, un tercio con ausentismo moderado que sube en temporada de lluvia, y un siete por ciento persistente, con rachas de cinco días. La silueta es baja, así que los presento como niveles para dosificar el apoyo, no como grupos rígidos. Esto le dice a la directora qué tipo de ayuda dar, no solo a quién.

## 11. Al cierre de octubre, 46 de los 68 alumnos en rojo faltaron de forma crónica en noviembre

(90 s, demo en vivo) Ahora el dashboard. [Abrir dashboard/index.html.] Simula lo que la directora habría visto al cerrar octubre de 2026, con el modelo entrenado solo con años anteriores. Arriba está el hallazgo y la curva de ganancia. Abajo, la lista: cada niño con su riesgo, el semáforo, los motivos en lenguaje simple y la acción recomendada. [Filtrar por C08, abrir un alumno, marcar como atendido.] Si activo "resultado real", vemos que 46 de los 68 en rojo sí faltaron de forma crónica en noviembre, y solo 8 de los verdes se escaparon. Más abajo están las métricas, la exploración y los segmentos.

## 12. La plataforma pasa de “¿quién faltó?” a “¿quién va a faltar y qué hago?”

(55 s) ¿Qué valor agrega? Sunshine Garden ya registra la asistencia; ahora también anticipa. La conexión es concreta: un proceso mensual lee los datos, aplica el modelo guardado y escribe el resultado en una tabla nueva de Supabase, protegida para que solo el personal la vea, nunca el portal de padres. El panel muestra el semáforo y deja marcar a quién ya se llamó, para medir después si funciona. En el jardín real esto serían cinco o seis llamadas al mes, una carga razonable. Y hay evidencia: informar a los padres reduce el ausentismo crónico cerca de 10 por ciento.

## 13. Anticipar el ausentismo es posible con un modelo simple y explicable

(45 s) Concluyo: sí se puede anticipar el ausentismo con un mes de ventaja, y lo hace un modelo simple que se puede explicar. La señal más fuerte es el historial del niño. El valor está en los casos nuevos. Y soy claro con la limitación principal: los datos son simulados y el modelo es moderado, con un AUC de 0.74. Demuestra el método, no prueba los efectos en el jardín real.

## 14. Qué hacer desde el próximo año lectivo

(45 s) Mis recomendaciones: llamar a los rojos cada cierre de mes y escribir a los amarillos; reforzar los recordatorios en mayo y agosto, antes de los meses críticos; priorizar los centros rurales y a las familias con transporte difícil; y, muy importante, que la plataforma registre el motivo de cada falta y cada contacto, porque eso permitirá reentrenar con datos reales, calibrar las probabilidades y medir si las llamadas funcionan.

## 15. ¿Preguntas?

(15 s) Eso es todo. El código, el notebook, los datos sintéticos, el dashboard y el documento están en el repositorio. Quedo atento a sus preguntas.

Los tiempos entre paréntesis son máximos por diapositiva. Leído a ritmo normal (≈140 palabras por minuto), el guion dura unos 8.5 min; con pausas y la demo en vivo del dashboard queda en 10-11 min.
