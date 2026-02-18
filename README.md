# 🚀 Sistema de Análisis del Mercado Laboral TI en México

**Análisis automatizado de ofertas de empleo TI - OCC.com.mx**

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28%2B-red.svg)](https://streamlit.io/)
[![Selenium](https://img.shields.io/badge/Selenium-4.15%2B-green.svg)](https://selenium-python.readthedocs.io/)
[![Status](https://img.shields.io/badge/Status-Active-success.svg)]()

## 📊 Descripción del Proyecto

Sistema completo para extraer, analizar y visualizar ofertas de empleo del sector Tecnologías de la Información (TI) en México desde OCC.com.mx. Perfecto para:

- 👨‍💻 **Profesionales TI** que buscan trabajo
- 🏢 **Recursos Humanos** analizando tendencias del mercado
- 📈 **Estudiantes** investigando el mercado laboral
- 🔍 **Data Scientists** practicando web scraping y análisis

## 🎯 Características Principales

### 🔍 **Scraping Inteligente**
- Extracción automática de ofertas con Selenium
- Búsqueda personalizable mediante archivo de configuración
- Manejo de errores y reinicios automáticos
- Filtrado de ofertas irrelevantes

### 📊 **Procesamiento de Datos**
- Limpieza y normalización de datos
- Clasificación automática por rol, nivel y modalidad
- Procesamiento inteligente de salarios
- Detección de duplicados y datos inválidos

### 📈 **Análisis Estadístico**
- Distribución por roles, ubicaciones y niveles
- Análisis salarial completo (promedio, mediana, rango)
- Tendencias del mercado laboral TI
- Gráficos profesionales automáticos

### 🎨 **Dashboard Interactivo**
- Visualización en tiempo real con Streamlit
- Filtros avanzados por múltiples criterios
- Métricas clave del mercado
- Exportación de datos filtrados
- Gráficos interactivos con Plotly

## 🗂️ Estructura del Proyecto
analisis-mercado-ti/
├── 📁 config.txt # Configuración de búsqueda
├── 📁 main.py # Script principal de scraping
├── 📁 filter_results.py # Procesamiento y análisis
├── 📁 interactive_dashboard.py # Dashboard web
├── 📁 requirements.txt # Dependencias
├── 📁 README.md # Documentación
├── 📁 datos/
│ ├── 📄 ofertas_occ_.csv # Datos extraídos
│ └── 📄 ofertas_analizadas_.csv # Datos procesados
└── 📁 imagenes/
└── 📄 analisis_mercado_laboral.png # Gráficos generados


## 🛠️ Instalación y Configuración

### Prerrequisitos

1. **Python 3.8 o superior**
2. **Google Chrome** instalado
3. **ChromeDriver** compatible (se descarga automáticamente con webdriver-manager)
4. Conexión a internet

### Instalación Paso a Paso

```bash
# 1. Clonar o descargar el proyecto
git clone <tu-repositorio>
cd analisis-mercado-ti

# 2. Crear entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o
venv\Scripts\activate     # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Instalar webdriver-manager (opcional pero recomendado)
pip install webdriver-manager

# 1. Crear archivo de configuración
echo "data-analyst
data-scientist
business-intelligence
python
sql
machine-learning
power-bi" > config.txt

# 2. Ejecutar el scraper
python main.py

# 3. Procesar los datos
python filter_results.py

# 4. Iniciar el dashboard
streamlit run interactive_dashboard.py

Problemas Comunes
Problema	Solución
ChromeDriver no encontrado	Instalar webdriver-manager y actualizar main.py
Error de encoding en CSV	Asegurar encoding='utf-8-sig' al guardar
Dashboard no carga datos	Verificar que filter_results.py se ejecutó
Scraping bloqueado	Aumentar time.sleep() o usar proxies
Gráficos no se generan	Instalar matplotlib y seaborn

MIT License

Copyright (c) [2026] [Jesús Alejandro López Padrón]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Análisis automatizado de ofertas de empleo TI - OCC.com.mx"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
