# GitHub y deploy (Streamlit Cloud)

## 1. Subir el proyecto a GitHub

### Primera vez (repo nuevo)

1. Crea un repo vacío en [github.com/new](https://github.com/new) (sin README).
2. En PowerShell:

```powershell
cd C:\Users\Gabriel\Downloads\modelo_mora_produccion
git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
git push -u origin main
```

### Si ya tienes commits locales

```powershell
cd C:\Users\Gabriel\Downloads\modelo_mora_produccion
git status
git add app/ predict.py config.json requirements.txt modelo_mora_futura.pkl README.md .gitignore .streamlit/ scripts/ etl/
git commit -m "Dashboard prevencion mora Streamlit"
git push -u origin main
```

### Desde Cursor

- Panel **Source Control** → **Publish Branch** o **Push**.

**Incluir en el repo:** `modelo_mora_futura.pkl` (~14 MB). Sin él, el deploy no puede hacer scoring.

**No subir:** `muestras_para_carga/`, `data/demo_socios.csv`, `.env` (están en `.gitignore`).

---

## 2. Deploy en Streamlit Community Cloud (gratis)

1. Entra a [share.streamlit.io](https://share.streamlit.io) e inicia sesión con **GitHub**.
2. **Create app** → elige tu repositorio y rama `main`.
3. **Main file path:** `app/streamlit_app.py`
4. **App URL:** la que te asignen (ej. `https://tu-app.streamlit.app`).
5. Clic en **Deploy**.

Primera vez puede tardar 3–5 min (instala `requirements.txt` y LightGBM).

### En producción: cargar datos

El deploy **no** trae tus CSV de prueba. En la app publicada:

1. Abre **Cargar datos**.
2. Sube `muestras_para_carga/socios_para_scoring.csv` (generado en tu PC).
3. **Ejecutar scoring**.

---

## 3. Generar archivos de prueba (en tu PC)

```powershell
cd C:\Users\Gabriel\Downloads\modelo_mora_produccion
python scripts/generate_muestras.py
```

Salida en `muestras_para_carga/`:

| Archivo | Uso |
|---------|-----|
| `socios_para_scoring.csv` | Subir en **Cargar datos** |
| `socios_mini_5.csv` | Prueba rápida (5 socios) |
| `resultados_esperados_referencia.csv` | Comparar predicciones (opcional) |

---

## 4. Problemas frecuentes

| Problema | Solución |
|----------|----------|
| App sin modelo | Verifica que `modelo_mora_futura.pkl` está en GitHub |
| Error de memoria | Sube `socios_mini_5.csv` en lugar del archivo grande |
| Push rechazado | `git pull origin main --rebase` y vuelve a push |
| pkl > 100 MB | Usa [Git LFS](https://git-lfs.com/) |

---

## 5. Comandos útiles

```powershell
# Correr local
streamlit run app/streamlit_app.py

# Ver remoto
git remote -v

# Actualizar GitHub después de cambios
git add -A
git commit -m "Descripcion del cambio"
git push
```
