# Datos scraper y discotecas de Madrid

Proyecto de scraping y análisis de eventos de discotecas de Madrid publicados en AppLinkers.

## Contenido

- `applinkers_scraper.py`: recorre el calendario de AppLinkers y guarda los eventos en CSV.
- `datos_csv/`: datos actuales del scraper para Fitz, Vandido, SAINT CLUB, JOY ESLAVA y otras discotecas.
- `analisis.py`: limpia y analiza los CSV; genera tablas y gráficos.
- `datos_historicos_usados/`: conjunto histórico utilizado para el análisis del proyecto.
- `resultados/`: tablas CSV y gráficos PNG generados a partir de los datos históricos.

## Dependencias

El proyecto utiliza pandas, Matplotlib y Selenium. Instala las versiones indicadas en `requirements.txt` con:

```bash
pip install -r requirements.txt
```

## Ejecución

Para recopilar los datos actuales:

```bash
python applinkers_scraper.py
```

Para analizar los datos actuales:

```bash
python analisis.py
```

Para regenerar los resultados con los datos históricos:

```bash
python analisis.py --datos datos_historicos_usados --salida resultados
```
