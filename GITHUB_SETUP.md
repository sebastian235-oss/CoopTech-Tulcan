# Subir a GitHub

El proyecto ya tiene commit local en la rama `main`.

## Opción A — Repo nuevo en GitHub (web)

1. Ve a [github.com/new](https://github.com/new)
2. Nombre sugerido: `mora-prevencion-demo` (público o privado)
3. **No** marques “Add README” (ya existe en el proyecto)
4. Crea el repo y copia la URL, por ejemplo:
   `https://github.com/TU_USUARIO/mora-prevencion-demo.git`

En PowerShell:

```powershell
cd C:\Users\Gabriel\Downloads\modelo_mora_produccion
git remote add origin https://github.com/TU_USUARIO/mora-prevencion-demo.git
git push -u origin main
```

## Opción B — Repo que ya tienes

Si ya creaste el repo en GitHub:

```powershell
cd C:\Users\Gabriel\Downloads\modelo_mora_produccion
git remote add origin https://github.com/TU_USUARIO/TU_REPO.git
git push -u origin main
```

Si `origin` ya existe:

```powershell
git remote set-url origin https://github.com/TU_USUARIO/TU_REPO.git
git push -u origin main
```

## Opción C — Desde Cursor

1. Panel **Source Control** → **Publish Branch**
2. Elige la cuenta de GitHub y el nombre del repo
3. Confirma el push

## Deploy Streamlit Cloud

1. [share.streamlit.io](https://share.streamlit.io) → Sign in with GitHub
2. **New app** → selecciona el repo → rama `main`
3. **Main file path:** `app/streamlit_app.py`
4. Deploy

El modelo `.pkl` (~14 MB) ya está en el commit.

## Datos de demo

`data/demo_socios.csv` está en `.gitignore` (privacidad/tamaño). En local ya lo tienes; en Streamlit Cloud usa **Cargar / Scoring** para subir el CSV.
