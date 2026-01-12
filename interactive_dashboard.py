import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import glob
import os

st.set_page_config(page_title="Análisis Mercado TI México", layout="wide")
st.title(" Dashboard: Análisis del Mercado Laboral TI en México")
st.markdown("Análisis interactivo de ofertas de empleo en Data Science, BI y Analytics")

@st.cache_data
def load_data():
    try:
        # Buscar todos los archivos que coincidan con el patrón del script de filtro
        archivos = glob.glob('ofertas_analizadas_*.csv')
        
        if not archivos:
            st.error("⚠️ No se encontraron archivos de ofertas analizadas.")
            st.info("Ejecuta primero 'filter_results.py'.")
            return pd.DataFrame()
            
        # Seleccionar el archivo más reciente por fecha de creación
        archivo_mas_reciente = max(archivos, key=os.path.getctime)
        
        # Mostrar qué archivo se está usando (útil para debug)
        st.toast(f"Cargando datos de: {archivo_mas_reciente}")
        
        df = pd.read_csv(archivo_mas_reciente)
        
        # Renombrar columnas para compatibilidad (si es necesario)
        if 'Nivel_Experiencia' in df.columns:
            df = df.rename(columns={'Nivel_Experiencia': 'Nivel'})
        
        return df
        
    except Exception as e:
        st.error(f"❌ Error crítico al cargar datos: {e}")
        return pd.DataFrame()

# CARGAR DATOS USANDO LA FUNCIÓN
df = load_data()

if df.empty:
    st.stop()

if 'df_original' not in st.session_state:
    st.session_state.df_original = df.copy()

st.sidebar.header(" Filtros Avanzados")

# Filtro por Rol
if 'Rol' in df.columns:
    roles_seleccionados = st.sidebar.multiselect(
        "Selecciona los roles:",
        options=df['Rol'].unique(),
        default=df['Rol'].unique()[:3] if len(df['Rol'].unique()) > 3 else df['Rol'].unique()
    )
    if roles_seleccionados:
        df = df[df['Rol'].isin(roles_seleccionados)]

# Filtro por Nivel
if 'Nivel' in df.columns:
    niveles_seleccionados = st.sidebar.multiselect(
        "Selecciona los niveles:",
        options=df['Nivel'].unique(),
        default=df['Nivel'].unique()
    )
    if niveles_seleccionados:
        df = df[df['Nivel'].isin(niveles_seleccionados)]

# Filtro por Ubicación
if 'Ubicacion' in df.columns:
    ciudades = st.sidebar.multiselect(
        "Selecciona ciudades:",
        options=sorted(df['Ubicacion'].unique()),
        default=[]
    )
    if ciudades:
        df = df[df['Ubicacion'].isin(ciudades)]

# Filtro por Salario
if 'Salario_Limpio' in df.columns and df['Salario_Limpio'].notna().any():
    salario_min = float(df['Salario_Limpio'].min())
    salario_max = float(df['Salario_Limpio'].max())
    salario_range = st.sidebar.slider(
        "Rango de salario (MXN):",
        min_value=int(salario_min),
        max_value=int(salario_max),
        value=(int(salario_min * 0.8), int(salario_max * 1.2) if salario_max > 0 else 100000)
    )
    df = df[(df['Salario_Limpio'] >= salario_range[0]) & 
            (df['Salario_Limpio'] <= salario_range[1])]

# Filtro por Modalidad
if 'Modalidad' in df.columns:
    modalidades = st.sidebar.multiselect(
        "Modalidad de trabajo:",
        options=df['Modalidad'].dropna().unique(),
        default=[]
    )
    if modalidades:
        df = df[df['Modalidad'].isin(modalidades)]

# Botón para restablecer filtros
if st.sidebar.button(" Restablecer Filtros"):
    df = st.session_state.df_original.copy()
    st.rerun()

tab1, tab2, tab3, tab4 = st.tabs([" Resumen General", " Análisis Salarial", 
                                  " Distribución Geográfica", " Detalles Completos"])

with tab1:
    st.subheader(" Métricas Clave del Mercado")
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    with col1:
        st.metric("Total Ofertas", len(df), 
                 delta=None if len(df) == len(st.session_state.df_original) else 
                 f"{len(df) - len(st.session_state.df_original)}")
    
    with col2:
        ofertas_con_salario = df['Salario_Limpio'].notna().sum() if 'Salario_Limpio' in df.columns else 0
        st.metric("Ofertas con Salario", ofertas_con_salario)
    
    with col3:
        if ofertas_con_salario > 0:
            salario_promedio = df['Salario_Limpio'].mean()
            st.metric("Salario Promedio", f"${salario_promedio:,.0f} MXN")
        else:
            st.metric("Salario Promedio", "N/A")
    
    with col4:
        ciudades_unicas = df['Ubicacion'].nunique() if 'Ubicacion' in df.columns else 0
        st.metric("Ciudades", ciudades_unicas)
    
    with col5:
        empresas_unicas = df['Empresa'].nunique() if 'Empresa' in df.columns else 0
        st.metric("Empresas", empresas_unicas)
    
    with col6:
        if 'Modalidad' in df.columns:
            remoto_count = df[df['Modalidad'].str.contains('Remoto|remoto|Híbrido|híbrido', na=False)].shape[0]
            st.metric("Remoto/Híbrido", remoto_count)
        else:
            st.metric("Modalidad", "N/A")
    
    st.subheader(" Distribución Visual de Ofertas")
    col1, col2 = st.columns(2)
    
    with col1:
        if ofertas_con_salario > 0 and 'Rol' in df.columns:
            fig_salarios = px.box(df, x='Rol', y='Salario_Limpio', 
                                 title='Distribución de Salarios por Rol',
                                 labels={'Salario_Limpio': 'Salario Mensual (MXN)', 'Rol': 'Rol'},
                                 color='Rol')
            fig_salarios.update_layout(showlegend=False)
            st.plotly_chart(fig_salarios, use_container_width=True)
        else:
            st.info("No hay datos de salario disponibles para mostrar el gráfico.")
    
    with col2:
        if 'Ubicacion' in df.columns:
            top_ciudades = df['Ubicacion'].value_counts().head(10)
            if not top_ciudades.empty:
                fig_ciudades = px.bar(x=top_ciudades.values, y=top_ciudades.index,
                                     orientation='h',
                                     title='Top 10 Ciudades con Más Ofertas',
                                     labels={'x': 'Número de Ofertas', 'y': 'Ciudad'},
                                     color=top_ciudades.values,
                                     color_continuous_scale='Blues')
                st.plotly_chart(fig_ciudades, use_container_width=True)
    
    if 'Nivel' in df.columns:
        st.subheader(" Distribución por Nivel de Experiencia")
        nivel_counts = df['Nivel'].value_counts()
        if not nivel_counts.empty:
            fig_nivel = px.pie(values=nivel_counts.values, names=nivel_counts.index,
                              title='Proporción de Ofertas por Nivel',
                              hole=0.3)
            st.plotly_chart(fig_nivel, use_container_width=True)
    
    st.subheader(" Insights Automáticos")
    insight_col1, insight_col2, insight_col3 = st.columns(3)
    
    with insight_col1:
        if ofertas_con_salario > 0 and 'Rol' in df.columns:
            salario_por_rol = df.groupby('Rol')['Salario_Limpio'].mean()
            if not salario_por_rol.empty:
                rol_mejor_pagado = salario_por_rol.idxmax()
                salario_max = salario_por_rol.max()
                st.info(f"Rol mejor pagado: {rol_mejor_pagado}\n\nSalario promedio: ${salario_max:,.0f} MXN")
    
    with insight_col2:
        if 'Ubicacion' in df.columns:
            ciudad_top = df['Ubicacion'].value_counts()
            if not ciudad_top.empty:
                ciudad_mas_ofertas = ciudad_top.idxmax()
                cantidad = ciudad_top.max()
                st.info(f"Ciudad con más oportunidades: {ciudad_mas_ofertas}\n\nOfertas disponibles: {cantidad}")
    
    with insight_col3:
        if 'Nivel' in df.columns:
            nivel_mas_demandado = df['Nivel'].value_counts()
            if not nivel_mas_demandado.empty:
                nivel_top = nivel_mas_demandado.idxmax()
                st.info(f" Nivel más demandado: {nivel_top}\n\n**% del total:** {nivel_mas_demandado.max()/len(df)*100:.1f}%")

with tab2:
    st.subheader(" Análisis Salarial Detallado")
    if ofertas_con_salario > 0:
        col1, col2 = st.columns(2)
        
        with col1:
            fig_hist = px.histogram(df, x='Salario_Limpio', 
                                   title='Distribución de Salarios',
                                   labels={'Salario_Limpio': 'Salario Mensual (MXN)', 'count': 'Frecuencia'},
                                   nbins=30)
            st.plotly_chart(fig_hist, use_container_width=True)
        
        with col2:
            if 'Nivel' in df.columns:
                fig_salario_nivel = px.box(df, x='Nivel', y='Salario_Limpio',
                                          title='Salarios por Nivel de Experiencia',
                                          labels={'Salario_Limpio': 'Salario Mensual (MXN)', 'Nivel': 'Nivel'})
                st.plotly_chart(fig_salario_nivel, use_container_width=True)
        
        st.subheader(" Estadísticas Descriptivas de Salarios")
        if 'Salario_Limpio' in df.columns:
            stats_df = df['Salario_Limpio'].describe().reset_index()
            stats_df.columns = ['Métrica', 'Valor (MXN)']
            stats_df['Valor (MXN)'] = stats_df['Valor (MXN)'].apply(lambda x: f"${x:,.2f}")
            st.table(stats_df)
    else:
        st.warning("No hay datos de salario disponibles para análisis.")

with tab3:
    st.subheader(" Distribución Geográfica")
    if 'Ubicacion' in df.columns:
        col1, col2 = st.columns(2)
        
        with col1:
            ofertas_por_ciudad = df['Ubicacion'].value_counts().reset_index()
            ofertas_por_ciudad.columns = ['Ciudad', 'Ofertas']
            fig_mapa = px.treemap(ofertas_por_ciudad, path=['Ciudad'], values='Ofertas',
                                 title='Distribución de Ofertas por Ciudad',
                                 color='Ofertas', color_continuous_scale='RdYlGn')
            st.plotly_chart(fig_mapa, use_container_width=True)
        
        with col2:
            top_15 = df['Ubicacion'].value_counts().head(15)
            fig_top15 = px.bar(x=top_15.values, y=top_15.index,
                              orientation='h',
                              title='Top 15 Ciudades con Más Ofertas',
                              labels={'x': 'Número de Ofertas', 'y': 'Ciudad'},
                              color=top_15.values)
            st.plotly_chart(fig_top15, use_container_width=True)
        
        if ofertas_con_salario > 0:
            st.subheader(" Salarios Promedio por Ciudad (Top 10)")
            salario_por_ciudad = df.groupby('Ubicacion')['Salario_Limpio'].mean().sort_values(ascending=False).head(10)
            if not salario_por_ciudad.empty:
                fig_salario_ciudad = px.bar(x=salario_por_ciudad.values, y=salario_por_ciudad.index,
                                           orientation='h',
                                           title='Ciudades con Mejores Salarios Promedio',
                                           labels={'x': 'Salario Promedio (MXN)', 'y': 'Ciudad'},
                                           color=salario_por_ciudad.values)
                st.plotly_chart(fig_salario_ciudad, use_container_width=True)

with tab4:
    st.subheader(" Detalle Completo de Ofertas")   
    csv = df.to_csv(index=False).encode('utf-8')
    col_download, col_info = st.columns([1, 3])
    
    with col_download:
        st.download_button(
            label=" Descargar datos filtrados (CSV)",
            data=csv,
            file_name="ofertas_filtradas.csv",
            mime="text/csv",
            help="Descarga los datos actuales con los filtros aplicados"
        )
    
    with col_info:
        st.caption(f"Mostrando {len(df)} ofertas de {len(st.session_state.df_original)} totales")
    
    columnas_disponibles = ['Titulo', 'Empresa', 'Ubicacion', 'Salario', 'Rol', 'Nivel', 'Modalidad']
    columnas_disponibles = [col for col in columnas_disponibles if col in df.columns]
    
    columnas_seleccionadas = st.multiselect(
        "Selecciona columnas para mostrar:",
        options=columnas_disponibles,
        default=columnas_disponibles
    )  
    
    if columnas_seleccionadas:
        st.dataframe(
            df[columnas_seleccionadas].sort_values('Titulo' if 'Titulo' in df.columns else columnas_seleccionadas[0]),
            use_container_width=True,
            height=500,
            column_config={
                "Titulo": st.column_config.TextColumn(width="large"),
                "Empresa": st.column_config.TextColumn(width="medium"),
                "Ubicacion": st.column_config.TextColumn(width="medium"),
                "Salario": st.column_config.TextColumn(width="medium"),
                "Rol": st.column_config.TextColumn(width="medium"),
                "Nivel": st.column_config.TextColumn(width="small"),
                "Modalidad": st.column_config.TextColumn(width="small")
            }
        )
    else:
        st.warning("Selecciona al menos una columna para mostrar.")

st.divider()
footer_col1, footer_col2, footer_col3 = st.columns(3)

with footer_col1:
    st.caption(" Filtros aplicados: ")
    st.caption(f"- Roles: {len(roles_seleccionados) if 'roles_seleccionados' in locals() else 'Todos'}")
    st.caption(f"- Niveles: {len(niveles_seleccionados) if 'niveles_seleccionados' in locals() else 'Todos'}")

with footer_col2:
    st.caption(" Datos disponibles: ")
    st.caption(f"- Total registros: {len(st.session_state.df_original)}")
    st.caption(f"- Registros filtrados: {len(df)}")

with footer_col3:
    st.caption(" Última actualización: ")
    st.caption("Datos actualizados automáticamente")