from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import pandas as pd
import time
from datetime import datetime

# Configuración de Selenium
chrome_options = Options()
chrome_options.add_argument("--window-size=1920,1080")
chrome_options.add_argument("--disable-extensions")
chrome_options.add_argument("--proxy-server='direct://'")
chrome_options.add_argument("--proxy-bypass-list=*")
chrome_options.add_argument("--start-maximized")
chrome_options.add_argument('--headless')  # Ejecutar sin interfaz gráfica
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')
chrome_options.add_argument('--disable-blink-features=AutomationControlled')
chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

# Función para cargar términos desde un archivo externo
def cargar_configuracion(archivo='config.txt'):
    try:
        with open(archivo, 'r', encoding='utf-8') as f:
            # Lee líneas, quita espacios y omite líneas vacías
            terminos = [line.strip() for line in f if line.strip()]
        print(f"✅ Configuración cargada: {len(terminos)} términos encontrados.")
        return terminos
    except FileNotFoundError:
        print("⚠️ No se encontró config.txt, usando términos por defecto.")
        return ['data-analyst', 'python']

# Carga automática
terminos_busqueda = cargar_configuracion()

lista_ofertas_total = []
max_paginas_por_termino = 2

print("🚀 Iniciando scraping con Selenium")
print("=" * 70)

try:
    # Inicializar driver
    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(10)
    
    for termino in terminos_busqueda:
        print(f"\n🔍 Buscando ofertas para: '{termino}'")
        
        for pagina in range(1, max_paginas_por_termino + 1):
            print(f"   📄 Extrayendo página {pagina}...")
            
            # Construir URL
            if pagina == 1:
                url = f"https://www.occ.com.mx/empleos/de/{termino}/"
            else:
                url = f"https://www.occ.com.mx/empleos/de/{termino}/?page={pagina}"
            
            try:
                driver.get(url)
                
                # Esperar a que carguen las ofertas
                time.sleep(3)
                
                # Intentar diferentes selectores para encontrar las tarjetas de trabajo
                ofertas = []
                
                # Método 1: Por ID que empieza con 'jobcard-'
                try:
                    ofertas = driver.find_elements(By.CSS_SELECTOR, "div[id^='jobcard-']")
                except:
                    pass
                
                # Método 2: Por clase que contenga 'job' o 'card'
                if not ofertas:
                    try:
                        ofertas = driver.find_elements(By.CSS_SELECTOR, "article, div[class*='job'], div[class*='card']")
                    except:
                        pass
                
                # Método 3: Buscar todos los links que contengan '/empleo/'
                if not ofertas:
                    try:
                        links = driver.find_elements(By.CSS_SELECTOR, "a[href*='/empleo/']")
                        # Obtener los contenedores padre
                        ofertas = [link.find_element(By.XPATH, "./ancestor::div[1]") for link in links[:20]]
                    except:
                        pass
                
                if not ofertas:
                    print(f"    ⚠️  No se encontraron ofertas en página {pagina}")
                    
                    # Guardar HTML para debug
                    with open(f'debug_selenium_{termino}_p{pagina}.html', 'w', encoding='utf-8') as f:
                        f.write(driver.page_source)
                    print(f"    💾 HTML guardado para inspección")
                    break
                
                print(f"    ✅ Encontradas {len(ofertas)} ofertas")
                
                for i, oferta in enumerate(ofertas):
                    try:
                        # Obtener el HTML de la oferta
                        oferta_html = oferta.get_attribute('innerHTML')
                        
                        # Extraer TÍTULO
                        titulo = 'N/A'
                        try:
                            titulo_elem = oferta.find_element(By.CSS_SELECTOR, "h2")
                            titulo = titulo_elem.text.strip()
                        except:
                            try:
                                titulo_elem = oferta.find_element(By.TAG_NAME, "h2")
                                titulo = titulo_elem.text.strip()
                            except:
                                pass
                        
                        if not titulo or titulo == 'N/A':
                            continue
                        
                        # Filtrar ofertas irrelevantes
                        titulo_lower = titulo.lower()
                        excluir = ['chofer', 'conductor', 'velador', 'mecánico', 'enfermer', 'médico', 
                                   'odontólogo', 'contador', 'abogado', 'cajero', 'secretaria', 'vigilante']
                        if any(palabra in titulo_lower for palabra in excluir):
                            continue
                        
                        # Extraer EMPRESA
                        empresa = 'N/A'
                        try:
                            empresa_elem = oferta.find_element(By.CSS_SELECTOR, "a[class*='it-blank'], a[class*='company']")
                            empresa = empresa_elem.text.strip()
                        except:
                            pass
                        
                        # Extraer UBICACIÓN
                        ubicacion = 'N/A'
                        try:
                            ubicacion_elem = oferta.find_element(By.CSS_SELECTOR, "p[class*='text-sm']")
                            ubicacion = ubicacion_elem.text.strip()
                            if ',' in ubicacion:
                                ubicacion = ubicacion.split(',')[0].strip()
                        except:
                            pass
                        
                        # Extraer SALARIO
                        salario = 'Sueldo no mostrado'
                        try:
                            # Buscar cualquier elemento que contenga '$' o 'MXN'
                            texto_completo = oferta.text
                            if '$' in texto_completo:
                                lineas = texto_completo.split('\n')
                                for linea in lineas:
                                    if '$' in linea or 'MXN' in linea.upper():
                                        salario = linea.strip()
                                        break
                        except:
                            pass
                        
                        # Agregar a la lista
                        lista_ofertas_total.append({
                            'Titulo': titulo,
                            'Empresa': empresa,
                            'Ubicacion': ubicacion,
                            'Salario': salario,
                            'Pagina': pagina,
                            'Termino_Busqueda': termino
                        })
                        
                        # Mostrar primera oferta como ejemplo
                        if i == 0:
                            print(f"      📌 Ejemplo: {titulo[:50]}...")
                            print(f"        🏢 Empresa: {empresa[:30]}...")
                            print(f"        📍 Ubicación: {ubicacion[:30]}...")
                            print(f"        💰 Salario: {salario[:40]}...")
                    
                    except Exception as e:
                        continue
                
                # Pausa entre páginas
                time.sleep(2)
                
            except Exception as e:
                print(f"    ⚠️  Error en página {pagina}: {str(e)[:80]}")
                continue
    
    # Cerrar driver
    driver.quit()

except Exception as e:
    print(f"\n❌ Error general: {str(e)}")
    try:
        driver.quit()
    except:
        pass

# ========== GUARDAR DATOS ==========
if lista_ofertas_total:
    df = pd.DataFrame(lista_ofertas_total)
    df['Fecha_Extraccion'] = datetime.now().strftime('%Y-%m-%d')
    
    # Eliminar duplicados
    duplicados_totales = df.duplicated(subset=['Titulo', 'Empresa', 'Ubicacion']).sum()
    df_sin_dups = df.drop_duplicates(subset=['Titulo', 'Empresa', 'Ubicacion'])
    
    # Crear nombre de archivo
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_archivo = f'ofertas_occ_selenium_{timestamp}.csv'
    
    # Guardar CSV
    df_sin_dups.to_csv(nombre_archivo, index=False, encoding='utf-8-sig')
    
    # ========== MOSTRAR ESTADÍSTICAS ==========
    print(f"\n{'='*70}")
    print(f"✅ ¡SCRAPING COMPLETADO!")
    print(f"{'='*70}")
    print(f"   Total de ofertas obtenidas: {len(df)}")
    print(f"   Duplicados eliminados: {duplicados_totales}")
    print(f"   Ofertas únicas guardadas: {len(df_sin_dups)}")
    print(f"   📁 Archivo: '{nombre_archivo}'")
    
    # Estadísticas por término
    print(f"\n📊 Ofertas por término de búsqueda:")
    print("-" * 50)
    for term in terminos_busqueda:
        count = df_sin_dups[df_sin_dups['Termino_Busqueda'] == term].shape[0]
        if count > 0:
            print(f"   • {term:25s}: {count:3d} ofertas")
    
    # Estadísticas de salarios
    print(f"\n💰 Información salarial:")
    print("-" * 50)
    ofertas_con_salario = df_sin_dups[df_sin_dups['Salario'] != 'Sueldo no mostrado']
    print(f"   • Con salario informado: {len(ofertas_con_salario)}")
    print(f"   • Sin salario informado: {len(df_sin_dups) - len(ofertas_con_salario)}")
    
    if len(ofertas_con_salario) > 0:
        print(f"\n📋 Ejemplos de salarios:")
        print("-" * 50)
        for _, row in ofertas_con_salario.head(3).iterrows():
            print(f"   • {row['Titulo'][:40]}...")
            print(f"     💵 {row['Salario'][:50]}")
    
else:
    print("\n❌ No se extrajeron ofertas.")

print(f"\n{'='*70}")
print("🎯 Proceso completado.")
print(f"{'='*70}")