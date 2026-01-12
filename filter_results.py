import pandas as pd
import numpy as np
import re
import matplotlib.pyplot as plt
import seaborn as sns
import os
from datetime import datetime
import glob

print("=" * 70)
print("📊 SISTEMA DE ANÁLISIS DE MERCADO LABORAL TI")
print("=" * 70)

# ==================== 1. BUSCAR Y CARGAR DATASET ====================
print("\n📂 Buscando archivos de ofertas...")

# Buscar archivos CSV de ofertas (tanto selenium como requests)
archivos_ofertas = []
for patron in ['ofertas_occ_*.csv', 'ofertas_ampliadas_*.csv', 'ofertas_analizadas_*.csv']:
    archivos_ofertas.extend(glob.glob(patron))

if not archivos_ofertas:
    print("❌ No se encontraron archivos de ofertas.")
    print("   Asegúrate de ejecutar primero el scraper.")
    exit()

# Ordenar por fecha (más reciente primero)
archivos_ofertas.sort(reverse=True)

print(f"   ✅ Se encontraron {len(archivos_ofertas)} archivo(s)")
for i, archivo in enumerate(archivos_ofertas[:5], 1):
    tamanio = os.path.getsize(archivo) / 1024
    print(f"   {i}. {archivo} ({tamanio:.1f} KB)")

# Usar el más reciente
archivo_seleccionado = archivos_ofertas[0]
print(f"\n📥 Cargando: {archivo_seleccionado}")

try:
    # Intentar diferentes encodings
    for encoding in ['utf-8-sig', 'utf-8', 'latin-1', 'iso-8859-1']:
        try:
            df = pd.read_csv(archivo_seleccionado, encoding=encoding)
            print(f"   ✅ Archivo cargado con encoding: {encoding}")
            break
        except UnicodeDecodeError:
            continue
    else:
        raise Exception("No se pudo decodificar el archivo con ningún encoding")
    
    print(f"   📊 Ofertas totales: {len(df)}")
    print(f"   📋 Columnas: {', '.join(df.columns)}")
    
except FileNotFoundError:
    print("❌ Archivo no encontrado.")
    exit()
except Exception as e:
    print(f"❌ Error cargando archivo: {e}")
    exit()

# ==================== 2. VALIDAR ESTRUCTURA ====================
print("\n🔍 Validando estructura de datos...")

# Verificar columnas críticas
columnas_requeridas = ['Titulo', 'Empresa', 'Ubicacion', 'Salario']
columnas_faltantes = [col for col in columnas_requeridas if col not in df.columns]

if columnas_faltantes:
    print(f"   ⚠️  Columnas faltantes: {columnas_faltantes}")
    print("   Intentando renombrar columnas...")
    
    # Mapeo de nombres alternativos
    mapeo = {
        'titulo': 'Titulo',
        'title': 'Titulo',
        'empresa': 'Empresa',
        'company': 'Empresa',
        'ubicacion': 'Ubicacion',
        'location': 'Ubicacion',
        'salario': 'Salario',
        'salary': 'Salario'
    }
    
    df.rename(columns={col: mapeo.get(col.lower(), col) for col in df.columns}, inplace=True)
    
    # Verificar nuevamente
    columnas_faltantes = [col for col in columnas_requeridas if col not in df.columns]
    if columnas_faltantes:
        print(f"   ❌ No se pudieron encontrar: {columnas_faltantes}")
        exit()

print("   ✅ Estructura válida")

# Mostrar muestra de datos
print("\n📋 Primeras 3 filas:")
print(df[['Titulo', 'Empresa', 'Ubicacion']].head(3).to_string())

# ==================== 3. LIMPIEZA DE DATOS ====================
print("\n🧹 Limpiando datos...")

df_original = df.copy()
filas_iniciales = len(df)

# Eliminar duplicados exactos
duplicados = df.duplicated().sum()
if duplicados > 0:
    df = df.drop_duplicates()
    print(f"   • Duplicados completos eliminados: {duplicados}")

# Eliminar duplicados por título + empresa
if 'Titulo' in df.columns and 'Empresa' in df.columns:
    duplicados_titulo = df.duplicated(subset=['Titulo', 'Empresa']).sum()
    if duplicados_titulo > 0:
        df = df.drop_duplicates(subset=['Titulo', 'Empresa'])
        print(f"   • Duplicados de título+empresa eliminados: {duplicados_titulo}")

# Eliminar filas con título vacío
filas_vacias = df['Titulo'].isna().sum()
if filas_vacias > 0:
    df = df.dropna(subset=['Titulo'])
    print(f"   • Filas con título vacío eliminadas: {filas_vacias}")

# Eliminar títulos que son solo espacios
df = df[df['Titulo'].str.strip() != '']

print(f"   • Filas: {filas_iniciales} → {len(df)} (reducción: {filas_iniciales - len(df)})")

if len(df) == 0:
    print("❌ No hay datos después de la limpieza")
    exit()

# ==================== 4. PROCESAMIENTO DE SALARIOS ====================
print("\n💰 Procesando información salarial...")

def limpiar_salario(texto_salario):
    """Convierte texto de salario a valor numérico mensual"""
    if pd.isna(texto_salario):
        return np.nan
    
    texto = str(texto_salario).lower()
    
    # Casos donde no hay salario
    casos_sin_salario = [
        'no mostrado', 'confidencial', 'a convenir', 'negociable',
        'n/a', 'sueldo no mostrado', 'sin especificar', 'por definir'
    ]
    if any(caso in texto for caso in casos_sin_salario):
        return np.nan
    
    # Buscar todos los números
    patrones = re.findall(r'[\d,]+\.?\d*', texto)
    
    if not patrones:
        return np.nan
    
    # Convertir a números
    valores = []
    for patron in patrones:
        try:
            valor_str = patron.replace(',', '')
            valor = float(valor_str)
            # Filtrar valores muy pequeños (probablemente decimales mal formateados)
            if valor >= 1000:
                valores.append(valor)
        except:
            continue
    
    if not valores:
        return np.nan
    
    # Determinar periodicidad y multiplicador
    if any(kw in texto for kw in ['anual', 'año', 'anuales']):
        multiplicador = 1/12
    elif any(kw in texto for kw in ['semanal', 'semana']):
        multiplicador = 4.33
    elif any(kw in texto for kw in ['quincenal', 'quincena']):
        multiplicador = 2
    elif any(kw in texto for kw in ['hora', 'hr']):
        multiplicador = 160  # Asumiendo 40 hrs/semana
    else:
        # Por defecto asumimos mensual
        multiplicador = 1
    
    # Si hay dos valores, calcular promedio (rango salarial)
    if len(valores) == 2:
        promedio = sum(valores) / 2
    else:
        promedio = valores[0]
    
    salario_mensual = promedio * multiplicador
    
    # Validar que el salario esté en un rango razonable
    if salario_mensual < 5000 or salario_mensual > 500000:
        return np.nan
    
    return salario_mensual

# Aplicar limpieza de salarios
if 'Salario_Limpio' not in df.columns:
    df['Salario_Limpio'] = df['Salario'].apply(limpiar_salario)
    print("   ✅ Salarios procesados")
else:
    print("   ℹ️  Usando salarios ya procesados")

# Estadísticas de salarios
salarios_validos = df['Salario_Limpio'].notna().sum()
tasa_info = (salarios_validos / len(df) * 100) if len(df) > 0 else 0

print(f"   • Ofertas con salario: {salarios_validos}/{len(df)} ({tasa_info:.1f}%)")

if salarios_validos > 0:
    salario_promedio = df['Salario_Limpio'].mean()
    salario_mediano = df['Salario_Limpio'].median()
    salario_min = df['Salario_Limpio'].min()
    salario_max = df['Salario_Limpio'].max()
    
    print(f"   • Promedio: ${salario_promedio:,.0f} MXN")
    print(f"   • Mediana: ${salario_mediano:,.0f} MXN")
    print(f"   • Rango: ${salario_min:,.0f} - ${salario_max:,.0f} MXN")

# ==================== 5. CLASIFICACIÓN DE ROLES ====================
print("\n🎭 Clasificando ofertas por rol...")

# Cargar los mismos términos para saber qué estamos buscando
def cargar_terminos_config():
    """Carga términos desde config.txt"""
    archivos_config = ['config.txt', 'config/config.txt', 'data/config.txt']
    
    for archivo_config in archivos_config:
        try:
            with open(archivo_config, 'r', encoding='utf-8') as f:
                lineas = f.readlines()
                terminos = [line.strip().lower() for line in lineas if line.strip()]
                
                # Filtrar comentarios (líneas que empiezan con #)
                terminos = [t for t in terminos if not t.startswith('#')]
                
                if terminos:
                    print(f"   ✅ Config.txt cargado desde '{archivo_config}': {len(terminos)} términos válidos")
                    return terminos
                else:
                    print(f"   ⚠️  '{archivo_config}' está vacío o solo tiene comentarios")
        except FileNotFoundError:
            continue
        except UnicodeDecodeError:
            try:
                # Intentar con otro encoding si falla utf-8
                with open(archivo_config, 'r', encoding='latin-1') as f:
                    lineas = f.readlines()
                    terminos = [line.strip().lower() for line in lineas if line.strip()]
                    terminos = [t for t in terminos if not t.startswith('#')]
                    if terminos:
                        print(f"   ✅ Config.txt cargado con encoding latin-1: {len(terminos)} términos")
                        return terminos
            except:
                continue
        except Exception as e:
            print(f"   ⚠️  Error leyendo '{archivo_config}': {e}")
            continue
    
    print("   ⚠️  No se encontró config.txt válido, usando términos por defecto")
    return ['data-analyst', 'data-scientist', 'business-intelligence', 'analytics', 'python', 'sql']

terminos_config = cargar_terminos_config()

# Mostrar términos cargados
print(f"   📋 Términos cargados: {', '.join(terminos_config[:5])}" + 
      (f"..." if len(terminos_config) > 5 else ""))

# Función de clasificación genérica basada en config.txt
def clasificar_rol_generico(titulo):
    """Clasifica el rol basado en términos del config.txt"""
    if pd.isna(titulo):
        return 'No clasificado'
    
    titulo_lower = str(titulo).lower()
    
    # Normalizar términos: reemplazar guiones por espacios y crear variantes
    terminos_busqueda = []
    for termino in terminos_config:
        # Crear múltiples variantes para búsqueda
        terminos_busqueda.extend([
            termino,  # Original
            termino.replace('-', ' '),  # Sin guiones
            termino.replace('-', ''),   # Sin separadores
            termino.replace('analyst', 'analista'),  # Traducción español
            termino.replace('engineer', 'ingeniero'),  # Traducción español
            termino.replace('developer', 'desarrollador')  # Traducción español
        ])
    
    # Eliminar duplicados y vacíos
    terminos_busqueda = list(set([t for t in terminos_busqueda if t]))
    
    # Buscar si alguno de los términos está en el título
    for termino in terminos_busqueda:
        if termino and termino in titulo_lower:
            # Formatear para mostrar bonito
            termino_formateado = termino.replace('-', ' ')
            # Capitalizar cada palabra
            return ' '.join([palabra.capitalize() for palabra in termino_formateado.split()])
    
    # Si no encuentra ningún término, usar palabras clave técnicas generales
    palabras_tecnicas = {
        'TI General': ['python', 'sql', 'java', 'javascript', 'react', 'node', 
                      'programador', 'desarrollador', 'developer', 'ingeniero'],
        'Data': ['data', 'datos', 'analytics', 'analisis'],
        'BI': ['power bi', 'tableau', 'qlik', 'looker', 'business intelligence'],
        'Cloud': ['aws', 'azure', 'gcp', 'cloud', 'nube'],
        'DevOps': ['devops', 'sre', 'infraestructura', 'infrastructure']
    }
    
    for categoria, keywords in palabras_tecnicas.items():
        if any(kw in titulo_lower for kw in keywords):
            return categoria
    
    return 'Otros'

if 'Rol' not in df.columns:
    df['Rol'] = df['Titulo'].apply(clasificar_rol_generico)
    print("   ✅ Roles clasificados (basados en config.txt)")
else:
    print("   ℹ️  Usando roles ya clasificados")

# Mostrar distribución
roles_dist = df['Rol'].value_counts()
print(f"   • Roles identificados: {len(roles_dist)}")
for rol, count in roles_dist.head(5).items():
    print(f"     - {rol}: {count}")

# ==================== 6. CLASIFICACIÓN DE NIVEL ====================
print("\n📊 Clasificando por nivel de experiencia...")

def clasificar_nivel(titulo):
    """Clasifica el nivel de experiencia basado en keywords"""
    if pd.isna(titulo):
        return 'No especificado'
    
    titulo_lower = str(titulo).lower()
    
    # Niveles específicos
    niveles = {
        'Trainee/Practicante': ['trainee', 'practicante', 'intern', 'pasante', 'becario'],
        'Junior': ['jr', 'junior', 'jr.', 'associate', 'entry level', 'nivel i', 'i '],
        'Senior': ['sr', 'senior', 'sr.', 'lead', 'principal', 'architect', 'experto', 'especialista'],
        'Mid-Level': ['mid', 'semi', 'intermedio', 'nivel ii', 'ii ', 'ssr']
    }
    
    for nivel, keywords in niveles.items():
        if any(kw in titulo_lower for kw in keywords):
            return nivel
    
    return 'Mid-Level/No especificado'

if 'Nivel_Experiencia' not in df.columns:
    df['Nivel_Experiencia'] = df['Titulo'].apply(clasificar_nivel)
    print("   ✅ Niveles clasificados")
else:
    print("   ℹ️  Usando niveles ya clasificados")

niveles_dist = df['Nivel_Experiencia'].value_counts()
for nivel, count in niveles_dist.items():
    print(f"   • {nivel}: {count}")

# ==================== EXTRA: CLASIFICACIÓN DE MODALIDAD ====================
print("\n🏠 Clasificando modalidad de trabajo...")

def clasificar_modalidad(fila):
    texto_completo = (str(fila['Titulo']) + " " + str(fila['Ubicacion'])).lower()
    
    if any(x in texto_completo for x in ['remoto', 'remote', 'home office', 'desde casa']):
        return 'Remoto'
    elif any(x in texto_completo for x in ['híbrido', 'hibrido', 'hybrid']):
        return 'Híbrido'
    else:
        return 'Presencial'

if 'Modalidad' not in df.columns:
    df['Modalidad'] = df.apply(clasificar_modalidad, axis=1)
    print("   ✅ Modalidades clasificadas")

# Mostrar distribución de modalidades
modalidad_dist = df['Modalidad'].value_counts()
for modalidad, count in modalidad_dist.items():
    porcentaje = (count / len(df)) * 100
    print(f"   • {modalidad}: {count} ({porcentaje:.1f}%)")

# ==================== 7. ANÁLISIS ESTADÍSTICO ====================
print("\n" + "=" * 70)
print("📈 ANÁLISIS ESTADÍSTICO")
print("=" * 70)

# Distribución por Rol
print("\n🎯 DISTRIBUCIÓN POR ROL:")
rol_dist = df['Rol'].value_counts()
for rol, count in rol_dist.head(10).items():
    porcentaje = (count / len(df)) * 100
    barra = "█" * int(porcentaje / 2)
    print(f"   • {rol:30s}: {count:3d} ({porcentaje:5.1f}%) {barra}")

# Distribución por Nivel
print("\n💼 DISTRIBUCIÓN POR NIVEL:")
nivel_dist = df['Nivel_Experiencia'].value_counts()
for nivel, count in nivel_dist.items():
    porcentaje = (count / len(df)) * 100
    barra = "█" * int(porcentaje / 2)
    print(f"   • {nivel:30s}: {count:3d} ({porcentaje:5.1f}%) {barra}")

# Distribución por Modalidad
print("\n🏠 DISTRIBUCIÓN POR MODALIDAD:")
modalidad_dist = df['Modalidad'].value_counts()
for modalidad, count in modalidad_dist.items():
    porcentaje = (count / len(df)) * 100
    barra = "█" * int(porcentaje / 2)
    print(f"   • {modalidad:30s}: {count:3d} ({porcentaje:5.1f}%) {barra}")

# Top Ubicaciones
print("\n🌎 TOP 10 UBICACIONES:")
ubic_dist = df['Ubicacion'].value_counts().head(10)
for ubic, count in ubic_dist.items():
    porcentaje = (count / len(df)) * 100
    print(f"   • {ubic:30s}: {count:3d} ({porcentaje:5.1f}%)")

# Top Empresas
if 'Empresa' in df.columns:
    print("\n🏢 TOP 10 EMPRESAS:")
    empresa_dist = df['Empresa'].value_counts().head(10)
    for empresa, count in empresa_dist.items():
        if empresa != 'N/A':
            print(f"   • {empresa:30s}: {count:3d}")

# Salarios por Rol
if salarios_validos >= 5:
    print("\n💰 SALARIOS PROMEDIO POR ROL:")
    salarios_rol = df[df['Salario_Limpio'].notna()].groupby('Rol')['Salario_Limpio'].agg([
        ('count', 'count'),
        ('promedio', 'mean'),
        ('mediana', 'median'),
        ('min', 'min'),
        ('max', 'max')
    ]).round(0)
    
    salarios_rol = salarios_rol[salarios_rol['count'] >= 2].sort_values('promedio', ascending=False)
    
    for rol, datos in salarios_rol.head(10).iterrows():
        print(f"   • {rol:30s}: ${datos['promedio']:>8,.0f} MXN (n={int(datos['count'])})")
        print(f"     {'':32s}  Rango: ${datos['min']:,.0f} - ${datos['max']:,.0f}")

# Salarios por Modalidad
if salarios_validos >= 5:
    print("\n💰 SALARIOS PROMEDIO POR MODALIDAD:")
    salarios_modalidad = df[df['Salario_Limpio'].notna()].groupby('Modalidad')['Salario_Limpio'].agg([
        ('count', 'count'),
        ('promedio', 'mean'),
        ('mediana', 'median'),
        ('min', 'min'),
        ('max', 'max')
    ]).round(0)
    
    for modalidad, datos in salarios_modalidad.iterrows():
        print(f"   • {modalidad:30s}: ${datos['promedio']:>8,.0f} MXN (n={int(datos['count'])})")
        print(f"     {'':32s}  Rango: ${datos['min']:,.0f} - ${datos['max']:,.0f}")

# ==================== 8. VISUALIZACIONES ====================
print("\n📊 Generando visualizaciones...")

if len(df) >= 5:
    try:
        # Configurar estilo
        plt.style.use('default')
        sns.set_palette("husl")
        
        # Crear figura con subplots
        fig = plt.figure(figsize=(18, 14))
        gs = fig.add_gridspec(4, 2, hspace=0.3, wspace=0.3)
        
        fig.suptitle('Análisis del Mercado Laboral TI - OCC.com.mx', 
                     fontsize=18, fontweight='bold', y=0.995)
        
        # 1. Top 10 Roles
        ax1 = fig.add_subplot(gs[0, 0])
        rol_counts = df['Rol'].value_counts().head(10)
        colors1 = plt.cm.Set3(range(len(rol_counts)))
        ax1.barh(rol_counts.index, rol_counts.values, color=colors1)
        ax1.set_title('Top 10 Roles Más Demandados', fontweight='bold', fontsize=12)
        ax1.set_xlabel('Número de Ofertas')
        ax1.invert_yaxis()
        for i, v in enumerate(rol_counts.values):
            ax1.text(v + 0.5, i, str(v), va='center')
        
        # 2. Distribución por Nivel
        ax2 = fig.add_subplot(gs[0, 1])
        nivel_counts = df['Nivel_Experiencia'].value_counts()
        colors2 = plt.cm.Pastel1(range(len(nivel_counts)))
        wedges, texts, autotexts = ax2.pie(nivel_counts.values, labels=nivel_counts.index,
                                            autopct='%1.1f%%', startangle=90, colors=colors2)
        ax2.set_title('Distribución por Nivel de Experiencia', fontweight='bold', fontsize=12)
        for autotext in autotexts:
            autotext.set_color('black')
            autotext.set_fontweight('bold')
        
        # 3. Distribución por Modalidad
        ax3 = fig.add_subplot(gs[1, 0])
        modalidad_counts = df['Modalidad'].value_counts()
        colors3 = plt.cm.Set2(range(len(modalidad_counts)))
        wedges, texts, autotexts = ax3.pie(modalidad_counts.values, labels=modalidad_counts.index,
                                            autopct='%1.1f%%', startangle=90, colors=colors3)
        ax3.set_title('Distribución por Modalidad de Trabajo', fontweight='bold', fontsize=12)
        for autotext in autotexts:
            autotext.set_color('black')
            autotext.set_fontweight('bold')
        
        # 4. Top Ubicaciones
        ax4 = fig.add_subplot(gs[1, 1])
        top_ubic = df['Ubicacion'].value_counts().head(8)
        colors4 = plt.cm.Set2(range(len(top_ubic)))
        bars = ax4.barh(range(len(top_ubic)), top_ubic.values, color=colors4)
        ax4.set_yticks(range(len(top_ubic)))
        ax4.set_yticklabels(top_ubic.index)
        ax4.set_title('Top 8 Ubicaciones', fontweight='bold', fontsize=12)
        ax4.set_xlabel('Número de Ofertas')
        ax4.invert_yaxis()
        for i, v in enumerate(top_ubic.values):
            ax4.text(v + 0.5, i, str(v), va='center')
        
        # 5. Distribución de Salarios (si hay datos)
        ax5 = fig.add_subplot(gs[2, 0])
        if salarios_validos >= 10:
            salarios = df['Salario_Limpio'].dropna()
            ax5.hist(salarios, bins=20, color='lightcoral', edgecolor='black', alpha=0.7)
            ax5.axvline(salarios.mean(), color='red', linestyle='--', linewidth=2, label=f'Promedio: ${salarios.mean():,.0f}')
            ax5.axvline(salarios.median(), color='blue', linestyle='--', linewidth=2, label=f'Mediana: ${salarios.median():,.0f}')
            ax5.set_title('Distribución de Salarios', fontweight='bold', fontsize=12)
            ax5.set_xlabel('Salario Mensual (MXN)')
            ax5.set_ylabel('Frecuencia')
            ax5.legend()
        else:
            ax5.text(0.5, 0.5, 'Datos insuficientes\npara salarios\n(mínimo 10 requeridos)',
                    ha='center', va='center', fontsize=14)
            ax5.set_xlim(0, 1)
            ax5.set_ylim(0, 1)
            ax5.axis('off')
        
        # 6. Salarios por Rol
        ax6 = fig.add_subplot(gs[2, 1])
        if salarios_validos >= 5:
            salarios_rol_viz = df[df['Salario_Limpio'].notna()].groupby('Rol')['Salario_Limpio'].agg(['mean', 'count'])
            salarios_rol_viz = salarios_rol_viz[salarios_rol_viz['count'] >= 2].sort_values('mean', ascending=True).tail(8)
            
            colors6 = plt.cm.viridis(np.linspace(0.3, 0.9, len(salarios_rol_viz)))
            bars = ax6.barh(range(len(salarios_rol_viz)), salarios_rol_viz['mean'], color=colors6)
            ax6.set_yticks(range(len(salarios_rol_viz)))
            ax6.set_yticklabels(salarios_rol_viz.index)
            ax6.set_title('Salarios Promedio por Rol (Top 8)', fontweight='bold', fontsize=12)
            ax6.set_xlabel('Salario Mensual (MXN)')
            
            for i, (v, n) in enumerate(zip(salarios_rol_viz['mean'], salarios_rol_viz['count'])):
                ax6.text(v + 1000, i, f'${v:,.0f}\n(n={int(n)})', va='center', fontsize=9)
        else:
            ax6.text(0.5, 0.5, 'Datos insuficientes\npara salarios por rol',
                    ha='center', va='center', fontsize=14)
            ax6.axis('off')
        
        # 7. Salarios por Modalidad
        ax7 = fig.add_subplot(gs[3, 0])
        if salarios_validos >= 5:
            salarios_modalidad_viz = df[df['Salario_Limpio'].notna()].groupby('Modalidad')['Salario_Limpio'].agg(['mean', 'count'])
            
            colors7 = plt.cm.Paired(range(len(salarios_modalidad_viz)))
            bars = ax7.bar(range(len(salarios_modalidad_viz)), salarios_modalidad_viz['mean'], color=colors7)
            ax7.set_xticks(range(len(salarios_modalidad_viz)))
            ax7.set_xticklabels(salarios_modalidad_viz.index)
            ax7.set_title('Salarios Promedio por Modalidad', fontweight='bold', fontsize=12)
            ax7.set_ylabel('Salario Mensual (MXN)')
            
            for i, (v, n) in enumerate(zip(salarios_modalidad_viz['mean'], salarios_modalidad_viz['count'])):
                ax7.text(i, v + 1000, f'${v:,.0f}\n(n={int(n)})', ha='center', va='bottom', fontsize=9)
        else:
            ax7.text(0.5, 0.5, 'Datos insuficientes\npara salarios por modalidad',
                    ha='center', va='center', fontsize=14)
            ax7.axis('off')
        
        # 8. Top Empresas
        ax8 = fig.add_subplot(gs[3, 1])
        top_empresas = df[df['Empresa'] != 'N/A']['Empresa'].value_counts().head(8)
        if len(top_empresas) > 0:
            colors8 = plt.cm.Set3(range(len(top_empresas)))
            bars = ax8.barh(range(len(top_empresas)), top_empresas.values, color=colors8)
            ax8.set_yticks(range(len(top_empresas)))
            ax8.set_yticklabels(top_empresas.index)
            ax8.set_title('Top 8 Empresas con Más Ofertas', fontweight='bold', fontsize=12)
            ax8.set_xlabel('Número de Ofertas')
            ax8.invert_yaxis()
            
            for i, v in enumerate(top_empresas.values):
                ax8.text(v + 0.3, i, str(v), va='center')
        else:
            ax8.text(0.5, 0.5, 'Empresas no disponibles',
                    ha='center', va='center', fontsize=14)
            ax8.axis('off')
        
        # Guardar figura
        output_file = 'analisis_mercado_laboral.png'
        plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"   ✅ Visualización guardada: '{output_file}'")
        
        plt.close()
        
    except Exception as e:
        print(f"   ⚠️  Error generando gráficos: {e}")
        import traceback
        traceback.print_exc()
else:
    print(f"   ⚠️  Datos insuficientes para gráficos (mínimo 5 ofertas)")


# ==================== 8.5. CLASIFICACIÓN DE MODALIDAD PARA DASHBOARD ====================
print("\n🏠 Clasificando modalidad de trabajo (para Dashboard)...")

def detectar_modalidad(row):
    """Clasifica la modalidad basándose únicamente en el título"""
    if pd.isna(row['Titulo']):
        return 'No especificado'
    
    texto = str(row['Titulo']).lower()
    
    # Buscar palabras clave para cada modalidad
    if any(k in texto for k in ['remoto', 'remote', 'home office', 'home-office', 'desde casa', 'teletrabajo', 'distancia', 'en casa']):
        return 'Remoto'
    elif any(k in texto for k in ['hibrido', 'híbrido', 'hybrid', 'presencial/remoto', 'remoto/presencial']):
        return 'Híbrido'
    else:
        return 'Presencial'

# Si ya existe la columna Modalidad, reemplazarla con la nueva clasificación
df['Modalidad'] = df.apply(detectar_modalidad, axis=1)

print("   ✅ Modalidades clasificadas para Dashboard")
print(f"   • Distribución: {df['Modalidad'].value_counts().to_dict()}")

# Mostrar distribución de modalidades
modalidad_dist = df['Modalidad'].value_counts()
for modalidad, count in modalidad_dist.items():
    porcentaje = (count / len(df)) * 100
    print(f"   • {modalidad}: {count} ({porcentaje:.1f}%)")

# ==================== 9. GUARDAR RESULTADOS ====================
print("\n💾 Guardando resultados...")

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
archivo_final = f'ofertas_analizadas_{timestamp}.csv'

# Definir columnas a guardar (INCLUYENDO MODALIDAD)
columnas_guardar = ['Titulo', 'Empresa', 'Ubicacion', 'Salario', 'Salario_Limpio', 'Rol', 'Nivel_Experiencia', 'Modalidad']

# Agregar columnas opcionales si existen
for col in ['Termino_Busqueda', 'Pagina', 'Fecha_Extraccion']:
    if col in df.columns:
        columnas_guardar.append(col)

try:
    df[columnas_guardar].to_csv(archivo_final, index=False, encoding='utf-8-sig')
    print(f"   ✅ Dataset guardado: '{archivo_final}'")
except Exception as e:
    print(f"   ❌ Error guardando: {e}")

# ==================== 10. RESUMEN EJECUTIVO ====================
print("\n" + "=" * 70)
print("📋 RESUMEN EJECUTIVO")
print("=" * 70)

print(f"\n📊 ESTADÍSTICAS GENERALES:")
print(f"   • Ofertas originales: {len(df_original)}")
print(f"   • Ofertas únicas analizadas: {len(df)}")
print(f"   • Tasa de limpieza: {(1 - len(df)/len(df_original))*100:.1f}%")

if salarios_validos > 0:
    print(f"\n💰 INSIGHTS SALARIALES:")
    print(f"   • Promedio general: ${df['Salario_Limpio'].mean():,.0f} MXN")
    print(f"   • Mediana general: ${df['Salario_Limpio'].median():,.0f} MXN")
    print(f"   • Tasa de transparencia: {tasa_info:.1f}%")
    
    # Rol mejor pagado
    mejor_pagado = df[df['Salario_Limpio'].notna()].groupby('Rol')['Salario_Limpio'].mean()
    mejor_pagado = mejor_pagado[df.groupby('Rol').size() >= 2]
    if len(mejor_pagado) > 0:
        mejor_rol = mejor_pagado.idxmax()
        mejor_salario = mejor_pagado.max()
        print(f"   • Rol mejor pagado: {mejor_rol} (${mejor_salario:,.0f})")

print(f"\n🎯 TOP 3 ROLES MÁS DEMANDADOS:")
top_roles = df['Rol'].value_counts().head(3)
for i, (rol, count) in enumerate(top_roles.items(), 1):
    porcentaje = (count / len(df)) * 100
    print(f"   {i}. {rol}: {count} ofertas ({porcentaje:.1f}%)")

print(f"\n🌎 TOP 3 UBICACIONES:")
top_ubic = df['Ubicacion'].value_counts().head(3)
for i, (ubic, count) in enumerate(top_ubic.items(), 1):
    porcentaje = (count / len(df)) * 100
    print(f"   {i}. {ubic}: {count} ofertas ({porcentaje:.1f}%)")

print(f"\n🏠 DISTRIBUCIÓN POR MODALIDAD:")
modalidad_dist = df['Modalidad'].value_counts()
for modalidad, count in modalidad_dist.items():
    porcentaje = (count / len(df)) * 100
    print(f"   • {modalidad}: {count} ofertas ({porcentaje:.1f}%)")

print("\n" + "=" * 70)
print("✅ ANÁLISIS COMPLETADO")
print("=" * 70)

print(f"\n📁 Archivos generados:")
print(f"   1. {archivo_final}")
if os.path.exists('analisis_mercado_laboral.png'):
    print(f"   2. analisis_mercado_laboral.png")

print(f"\n💡 Próximos pasos sugeridos:")
print(f"   • Analizar tendencias por ubicación")
print(f"   • Comparar salarios entre niveles de experiencia")
print(f"   • Comparar salarios entre modalidades de trabajo")
print(f"   • Identificar habilidades más demandadas")
print(f"   • Crear alertas para roles específicos")