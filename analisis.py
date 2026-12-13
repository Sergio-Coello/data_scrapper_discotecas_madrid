
import argparse
import os
from pathlib import Path
import tempfile

BASE = Path(__file__).resolve().parent
CACHE = Path(tempfile.gettempdir()) / "grupo11-matplotlib-cache"
CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(CACHE))
os.environ.setdefault("XDG_CACHE_HOME", str(CACHE))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


ARCHIVOS = ["fitz", "vandido", "saint-club", "joy-eslava", "otras-discotecas"]
SALAS = ["Fitz", "Vandido", "SAINT CLUB", "JOY ESLAVA"]
OTRAS = "Otras discotecas"
GRUPOS = SALAS + [OTRAS]
DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
VERDE, GRIS, MORADO = "#287d62", "#7b8794", "#6b5ca5"
COLUMNAS = [
    "fecha", "nombre_evento", "discoteca", "ciudad", "hora",
    "precio_desde_eur", "condicion_lista_gratis", "edad_minima", "generos",
]


def preparar(carpeta):
    tablas = []
    for nombre in ARCHIVOS:
        archivo = carpeta / f"{nombre}.csv"
        tabla = pd.read_csv(archivo, encoding="utf-8-sig", dtype="string")
        faltan = set(COLUMNAS) - set(tabla.columns)
        if faltan:
            raise ValueError(f"{archivo.name}: faltan columnas {sorted(faltan)}")
        tabla = tabla[COLUMNAS].apply(lambda columna: columna.str.strip())
        tablas.append(tabla.replace("", pd.NA).assign(archivo_origen=archivo.name))

    datos = pd.concat(tablas, ignore_index=True)
    datos["fecha"] = pd.to_datetime(datos["fecha"], format="%Y-%m-%d")
    datos["precio_desde_eur"] = pd.to_numeric(
        datos["precio_desde_eur"].str.replace(",", ".", regex=False), errors="coerce"
    )
    datos["edad_minima"] = pd.to_numeric(datos["edad_minima"], errors="coerce")
    datos = datos.drop_duplicates(subset=COLUMNAS).copy()
    datos["dia_semana"] = datos["fecha"].dt.day_of_week.map(dict(enumerate(DIAS)))

    condicion = datos["condicion_lista_gratis"].str.upper()
    datos["tipo_lista"] = "Otra condición"
    datos.loc[condicion.isna(), "tipo_lista"] = "Sin anuncio"
    datos.loc[condicion.str.contains(r"\bCHICAS GRATIS\b", na=False), "tipo_lista"] = "Solo chicas"
    datos.loc[condicion.str.contains(r"\bLISTA GRATIS\b", na=False), "tipo_lista"] = "General"
    nombres_sala = {sala.casefold(): sala for sala in SALAS}
    datos["grupo_sala"] = datos["discoteca"].str.casefold().map(nombres_sala).fillna(OTRAS)
    return datos


def resumir(datos):
    precios = (
        datos.dropna(subset=["precio_desde_eur"])
        .groupby("dia_semana")["precio_desde_eur"]
        .agg(mediana="median", n="size")
        .reindex(DIAS)
    )

    edad = datos.assign(
        edad_conocida=datos["edad_minima"].notna(),
        minimo_18=datos["edad_minima"].eq(18).fillna(False),
        minimo_distinto_18=datos["edad_minima"].notna() & datos["edad_minima"].ne(18),
    )
    acceso = edad.groupby("grupo_sala").agg(
        n=("nombre_evento", "size"),
        edad_conocida=("edad_conocida", "sum"),
        minimo_18=("minimo_18", "sum"),
        minimo_distinto_18=("minimo_distinto_18", "sum"),
    ).reindex(GRUPOS, fill_value=0)
    acceso["sin_edad"] = acceso["n"] - acceso["edad_conocida"]

    lista = pd.crosstab(datos["grupo_sala"], datos["tipo_lista"])
    lista = lista.reindex(index=GRUPOS, fill_value=0)
    lista = lista.reindex(columns=["General", "Solo chicas", "Sin anuncio", "Otra condición"], fill_value=0)
    edades_otros = sorted(datos.loc[
        datos["edad_minima"].notna() & datos["edad_minima"].ne(18), "edad_minima"
    ].unique())
    return precios, acceso, lista, edades_otros


def guardar_graficos(carpeta, precios, acceso, lista, edades_otros):
    carpeta.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(11, 3))
    y = range(len(DIAS))
    medianas = precios["mediana"]
    ax.barh(y, medianas, color=VERDE)
    for valor, fila in zip(medianas, y):
        ax.text(valor + .3, fila, f"{valor:g} €", va="center", fontsize=9)
    ax.set_yticks(y, [f"{dia} (n={n})" for dia, n in zip(DIAS, precios["n"])])
    ax.invert_yaxis()
    ax.set_xlabel("Mediana del precio anunciado (€)")
    ax.set_title("Precio anunciado por día de la semana")
    ax.set_xlim(0, max(25, medianas.max() + 5))
    ax.grid(axis="x", color="#d8e2eb")
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(carpeta / "precios_por_dia.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 3))
    y = range(len(GRUPOS))
    alto = .36
    intervalo_otros = (
        f"{int(edades_otros[0])}–{int(edades_otros[-1])} años" if edades_otros else "ninguno"
    )
    barras_18 = ax.barh([v - alto / 2 for v in y], acceso["minimo_18"], alto,
                        label="Mínimo 18 años", color=VERDE)
    barras_otros = ax.barh([v + alto / 2 for v in y], acceso["minimo_distinto_18"], alto,
                           label=f"Demás mínimos: {intervalo_otros}",
                           color=MORADO)
    ax.bar_label(barras_18, padding=3)
    ax.bar_label(barras_otros, padding=3)
    ax.set_yticks(list(y), [f"{grupo} (edad conocida: {n}/{total})" for grupo, n, total in zip(GRUPOS, acceso["edad_conocida"], acceso["n"])])
    ax.invert_yaxis()
    ax.set_title("Edad mínima anunciada por grupo")
    fig.legend(*ax.get_legend_handles_labels(), frameon=False, ncol=2, loc="lower center",
               bbox_to_anchor=(.5, .01))
    ax.grid(axis="x", color="#d8e2eb")
    ax.set_axisbelow(True)
    fig.subplots_adjust(left=.31, right=.98, top=.82, bottom=.22)
    fig.savefig(carpeta / "acceso_por_edad.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    porcentajes = lista.div(lista.sum(axis=1), axis=0).mul(100)
    fig, ax = plt.subplots(figsize=(11, 3))
    colores = {
        "General": VERDE,
        "Solo chicas": MORADO,
        "Sin anuncio": GRIS,
    }
    izquierda = pd.Series(0.0, index=lista.index)
    tipos = [tipo for tipo in lista.columns if lista[tipo].sum()]
    for tipo in tipos:
        barras = ax.barh(range(len(GRUPOS)), porcentajes[tipo], left=izquierda,
                         label=tipo, color=colores.get(tipo, GRIS))
        etiquetas = [f"{v:.1f}%" if v >= 6 else "" for v in porcentajes[tipo]]
        ax.bar_label(barras, labels=etiquetas, label_type="center", color="white", fontsize=9)
        izquierda += porcentajes[tipo]
    ax.set_yticks(range(len(GRUPOS)), [f"{grupo} (n={n})" for grupo, n in zip(GRUPOS, lista.sum(axis=1))])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_title("Condiciones de gratuidad anunciadas")
    fig.legend(*ax.get_legend_handles_labels(), frameon=False, ncol=len(tipos),
               loc="lower center", bbox_to_anchor=(.5, .01))
    ax.grid(axis="x", color="#d8e2eb")
    ax.set_axisbelow(True)
    fig.subplots_adjust(left=.23, right=.98, top=.82, bottom=.22)
    fig.savefig(carpeta / "listas_por_sala.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def guardar_resultados(carpeta, datos, precios, acceso, lista, edades_otros):
    carpeta.mkdir(parents=True, exist_ok=True)
    datos.to_csv(carpeta / "eventos_limpios.csv", index=False, encoding="utf-8-sig")
    for nombre, tabla in [("precios_por_dia", precios), ("acceso_por_edad", acceso),
                          ("listas_por_sala", lista)]:
        tabla.to_csv(carpeta / f"{nombre}.csv", encoding="utf-8-sig")

    figuras = carpeta / "figuras"
    guardar_graficos(figuras, precios, acceso, lista, edades_otros)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datos", type=Path, default=BASE / "datos_csv")
    parser.add_argument("--salida", type=Path, default=BASE / "resultados")
    opciones = parser.parse_args()
    datos = preparar(opciones.datos)
    precios, acceso, lista, edades_otros = resumir(datos)
    guardar_resultados(opciones.salida, datos, precios, acceso, lista, edades_otros)
    print(f"{len(datos)} eventos de {datos['discoteca'].nunique()} salas.")
    print(f"Tablas y gráficos guardados en: {opciones.salida}")


if __name__ == "__main__":
    main()
