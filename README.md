# ¿Cuánto tarda en resolverse una solicitud de soporte? Dashboard de una mesa de servicio de TI

[![Abrir en Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://dashboard-mesa-servicio-ti.streamlit.app)

Dashboard interactivo que comunica los resultados del análisis exploratorio de datos (EDA) de los tickets de soporte de TI de una empresa colombiana del sector lácteo. Presenta qué tipo de solicitudes llegan a la mesa de servicio, por qué canales, cuánto tarda la solución, qué casos se demoran y si la diferencia entre la atención remota y la presencial es real o producto del azar.

El conjunto de datos contiene 83.566 tickets resueltos y abiertos entre enero de 2025 y septiembre de 2026, exportados de la herramienta de gestión de servicios GLPI. Se eligió porque es una base real, con los problemas de calidad de un registro operativo, porque combina variables categóricas, numéricas y temporales, y porque es la misma base del proyecto de grado del autor, que propone un modelo predictivo para estimar el tiempo de solución de los tickets.

El dashboard no es un análisis nuevo: es la extensión comunicativa del EDA de la Tarea 3 del curso, con los mismos datos y conclusiones, dirigida a quien toma decisiones en la mesa de servicio y no necesariamente conoce de estadística.

## Dashboard publicado

**[Abrir el dashboard en Streamlit Community Cloud](https://dashboard-mesa-servicio-ti.streamlit.app)**

![Dashboard funcionando: indicadores, filtros y visualizaciones](img/dashboard.png)

## Hallazgos principales del EDA

- **El caso típico se resuelve rápido, pero unos pocos casos tardan semanas.** La mitad de los tickets se resuelve en menos de 44 minutos, mientras que el promedio es de 3,3 días: un 16,8 % de casos muy prolongados eleva el promedio.
- **El 82,2 % de los tickets se resuelve dentro del tiempo de referencia** (3 días; 5 días para el ingreso de colaboradores). El ingreso de colaboradores es el proceso más rezagado: solo el 37,3 % de esos 1.103 tickets cumple su referencia.
- **La atención presencial tarda más que la remota:** el tiempo típico es de 17,7 horas frente a 8 minutos. La prueba t de Welch confirma que la diferencia no se debe al azar (p < 0,001), aunque en buena parte refleja que los casos presenciales son de otro tipo.
- **Las descripciones largas se asocian con tiempos más largos, pero sobre todo por la forma de registro:** la relación es moderada en toda la base (Spearman = 0,64) y casi desaparece (0,17 y 0,22) al separar los tickets que registró el mismo técnico que los resolvió.
- **Los canales de entrada están cambiando:** el volumen mensual bajó de 4.348 a 3.487 tickets entre 2025 y 2026, mientras el correo electrónico pasó del 11,4 % al 22,1 % de las solicitudes.

## Contenido del repositorio

| Archivo | Descripción |
|---|---|
| `app.py` | Código del dashboard |
| `data/tickets_mesa_servicio.csv` | Datos seudonimizados (5 MB, 83.566 filas y 8 columnas) |
| `narrativa.md` | Textos de la sección «Hallazgos», separados del código para editarlos sin tocar `app.py` |
| `requirements.txt` | Librerías con versión fija |
| `.streamlit/config.toml` | Tema visual del dashboard |
| `img/` | Capturas de pantalla |

### Datos y privacidad

El archivo publicado solo contiene la fecha de apertura, la prioridad, el canal de entrada, la forma de atención, el tipo de solicitud, si el técnico registró el caso, el número de palabras de la descripción y el tiempo de solución. No incluye nombres, correos, textos de las descripciones ni códigos de personas. Los datos se usan con autorización de la empresa para fines académicos.

## Ejecución local

Requisitos: Python 3.11 o superior y Git.

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/jdcocuyb/dashboard-mesa-servicio-ti.git
   cd dashboard-mesa-servicio-ti
   ```
2. Crear y activar un entorno virtual (opcional, recomendado):
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS / Linux
   source .venv/bin/activate
   ```
3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecutar el dashboard:
   ```bash
   streamlit run app.py
   ```
5. Abrir `http://localhost:8501` en el navegador.

## Autor

- **Estudiante:** Julián David Cocuy Berón
- **Curso:** Programación para el Análisis de Datos (203008069), grupo 24
- **Universidad:** Universidad Nacional Abierta y a Distancia (UNAD), Escuela de Ciencias Básicas, Tecnología e Ingeniería
- **Fecha:** diciembre de 2026
