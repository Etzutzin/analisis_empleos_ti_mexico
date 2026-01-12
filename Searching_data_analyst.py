import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime

def cargar_configuracion():
    """Lee los términos de búsqueda desde config.txt"""
    try:
        with open('config.txt', 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print("❌ Error: No se encontró config.txt")
        return []

def configurar_driver():
    """Configura el navegador en modo optimizado."""
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Ejecutar sin abrir ventana (opcional)
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")
    
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=chrome_options)

def scrap_occ():
    terminos = cargar_configuracion()
    if not terminos:
        return

    driver = configurar_driver()
    todas_las_ofertas = []

    for puesto in terminos:
        print(f"🔍 Buscando: {puesto}...")
        # Adaptamos el término para la URL (espacios por guiones)
        puesto_url = puesto.replace(" ", "-")
        url = f"https://www.occ.com.mx/empleos/de-{puesto_url}/"
        
        driver.get(url)
        time.sleep(3) # Espera inicial para carga

        try:
            # Esperar a que las tarjetas de empleo aparezcan
            wait = WebDriverWait(driver, 10)
            cards = wait.until(EC.presence_of_all_elements_located((By.CLASS_NAME, "job-card"))) # Ajustar clase según OCC actual

            for card in cards[:15]: # Limitamos a los primeros 15 por término para velocidad
                try:
                    titulo = card.find_element(By.TAG_NAME, "h2").text
                    # Agrega aquí tus otros selectores (Ubicación, Empresa, Salario)
                    todas_las_ofertas.append({
                        'Titulo': titulo,
                        'Termino_Busqueda': puesto,
                        'Fecha_Extraccion': datetime.now().strftime("%Y-%m-%d")
                    })
                except:
                    continue
        except Exception as e:
            print(f"⚠️ No se encontraron resultados para {puesto}")

    driver.quit()

    # Guardar resultados
    if todas_las_ofertas:
        df = pd.DataFrame(todas_las_ofertas)
        fecha_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"ofertas_occ_selenium_{fecha_str}.csv"
        df.to_csv(nombre_archivo, index=False, encoding='utf-8-sig')
        print(f"✅ Proceso terminado. Archivo guardado como: {nombre_archivo}")
    else:
        print("❌ No se recolectaron datos.")

if __name__ == "__main__":
    scrap_occ()