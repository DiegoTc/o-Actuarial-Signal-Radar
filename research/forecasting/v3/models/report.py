"""Render the research report and figures from the exact exported experiment rows."""
import math

from research.forecasting.v3.models.evaluation import accuracy, index
from research.forecasting.v3.models.inputs import KINDS, MARKET


def fmt(value, digits=2):
    return "—" if value is None else f"{value:,.{digits}f}"


def millions(value):
    return fmt(value / 1e6 if value is not None else None)


def percent(value):
    return "—" if value is None else f"{value:.1%}"


def md_row(*values):
    return "| " + " | ".join(str(v).replace("|", " / ") for v in values) + " |"


def render(folder, tables, snapshot, execution):
    selected = {(r["series"], r["code"], r["scenario"]): r for r in tables["model_selection.csv"] if r["selected"]}
    final = {(r["series"], r["code"], r["scenario"]): r for r in tables["metrics_selected_models.csv"] if r["phase"] == "evaluation"}
    forecasts = tables["forecasts_by_institution.csv"]
    out = ["# Forecast V3 · modelos por aseguradora y mercado", "",
           f"Corrida local **{execution.isoformat()}** · corte observado **30 de septiembre de 2026**.",
           f"Snapshot **{snapshot['snapshot_id']}** · recepción UTC {snapshot['download_timestamp']} · [manifiesto](manifest.json).",
           "", "## 1. Pronósticos individuales y selección de modelos", "",
           "MAE de evaluación en millones de la unidad de cada serie. La n cuenta pares origen–período; distintos horizontes pueden compartir el período. "
           "La selección usa el desarrollo comparable. Los resultados de evaluación se conservan fuera de la selección.", "",
           md_row("Serie", "Código", "Aseguradora", "Modelo seleccionado al corte", "Puntos futuros de 7", "MAE evaluación", "n", "Regla de selección"),
           md_row(*(["---"] * 8))]
    for kind in KINDS:
        rows = [r for r in forecasts if r["series"] == kind and r["scenario"] == "reporting_cutoff"]
        by_code = index(rows, ("code",))
        complete = {code for (code,), sample in by_code.items() if all(r["point"] is not None for r in sample)}
        any_forecasts = {code for (code,), sample in by_code.items() if any(r["point"] is not None for r in sample)}
        for (code,), sample in sorted(by_code.items()):
            n = sum(r["point"] is not None for r in sample)
            if not n:
                continue
            key = (kind, code, "reporting_cutoff")
            result = final.get(key, {})
            rule = selected[key]["selection_status"]
            out.append(md_row(kind, code, sample[0]["institution_name"], selected[key]["model"],
                              n, millions(result.get("mae")), result.get("n", 0), rule))
        out += ["", f"**{kind}**: {len(any_forecasts)} códigos con uno o más puntos y {len(complete)} con los siete horizontes.", ""]
        if kind != KINDS[-1]:
            out.extend([md_row("Serie", "Código", "Aseguradora", "Modelo seleccionado al corte", "Puntos futuros de 7", "MAE evaluación", "n", "Regla de selección"),
                        md_row(*(["---"] * 8))])
    out += [
        "El protocolo eligió por MAE común de desarrollo, con preferencia por parsimonia dentro del 1%. "
        "Cuando faltó desarrollo comparable se aplicó Seasonal Naive como referencia predeclarada, sujeto a historia suficiente al origen. "
        "Un fallo del modelo seleccionado queda como exclusión explícita. Véanse [selección](model_selection.csv), "
        "[comparación individual pareada](institution_model_comparison.csv) y [pronósticos y exclusiones individuales](forecasts_by_institution.csv).",
        "", "## 2. Mercado, comparación y coherencia", "",
        md_row("Serie", "Escenario", "Modelo directo seleccionado", "MAE directo de evaluación, millones", "n", "Método del mercado para los siete meses"),
        md_row(*(["---"] * 6)),
    ]
    for r in tables["hierarchy_selection.csv"]:
        key = (r["series"], MARKET, r["scenario"])
        stats = final.get(key, {})
        out.append(md_row(r["series"], r["scenario"], selected[key]["model"], millions(stats.get("mae")),
                          stats.get("n", 0), r["recommended_method"]))
    out.extend(["", "Por definición, top-down conserva el punto directo del mercado. Distribuye por participación histórica de los últimos 12 meses elegibles de "
                "la cohorte del origen y exige al menos seis meses emparejados. Bottom-up exige un pronóstico elegible para cada integrante. "
                "La reconciliación promedia por igual los dos vectores coherentes. Para Combinado el árbol tiene hojas por aseguradora **y clase**. "
                "Una asignación individual de una sola clase queda marcada como parcial y se excluye de las métricas de serie combinada individual.", "",
                md_row("Serie", "Escenario", "Método", "MAE", "RMSE", "n", "Meses distintos", "Revisión media", "Brecha máxima de coherencia"),
                md_row(*(["---"] * 9))])
    comparable = [r for r in tables["hierarchy_comparison_matched.csv"] if r["code"] == MARKET and r["phase"] == "evaluation"]
    for r in comparable:
        out.append(md_row(r["series"], r["scenario"], r["method"], millions(r["mae"]), millions(r["rmse"]),
                          r["n"], r["unique_targets"], millions(r["mean_absolute_forecast_revision"]),
                          fmt(r["max_absolute_coherence_gap"], 8)))
    for (kind, scenario), rows in sorted(index(comparable, ("series", "scenario")).items()):
        stats = {row["method"]: row for row in rows}
        best = min(rows, key=lambda row: row["mae"])
        change = 100 * (stats["reconciled"]["mae"] / stats["top_down"]["mae"] - 1) if stats["top_down"]["mae"] else None
        out.extend(["", f"En **{kind} / {scenario}**, el menor MAE de evaluación fue **{best['method']}** en {best['unique_targets']} meses distintos. "
                    f"El cambio del MAE reconciliado frente al directo fue **{fmt(change)}%**. Es un resultado descriptivo de esta muestra."])
    for scenario in ("reporting_cutoff", "lag_aware"):
        by_code = index((row for row in tables["hierarchy_comparison_matched.csv"]
                         if row["series"] == "Nacional" and row["scenario"] == scenario
                         and row["phase"] == "evaluation" and row["code"] != MARKET), ("code",))
        winners = {method: 0 for method in ("top_down", "bottom_up", "reconciled")}
        for rows in by_code.values():
            winners[min(rows, key=lambda row: row["mae"])["method"]] += 1
        out.extend(["", f"Para las **{len(by_code)}** aseguradoras Nacional emparejadas ({scenario}), "
                    f"el menor MAE correspondió a {winners['top_down']} con top-down, "
                    f"{winners['bottom_up']} con bottom-up y {winners['reconciled']} con reconciliación."])
    out.extend(["", "El mercado representado es la cobertura publicada por la CNBS para cada clase. Un mes con un reportante previo que falta o con "
                "algún saldo bloqueado se excluye del total evaluable. La comparación entre enfoques exige la misma cohorte observada y fechas emparejadas. "
                "En los escenarios sin muestra común de tres métodos, la referencia de mercado es la estimación directa. "
                "Los agregados Combinado son **PROVISIONAL_HNL_EQUIVALENT**, sumados sobre dos paneles de reportantes cuya cobertura legal completa está sin verificar. "
                "El pronóstico directo de esa serie se ajusta por separado, por lo que sus puntos pueden diferir de sumar los pronósticos directos Nacional y Extranjera.", "",
                "[Comparación de modelos del mercado](market_model_comparison.csv) · [comparación de enfoques](hierarchy_comparison_matched.csv) · "
                "[comparación por horizonte y nivel](hierarchy_metrics_by_horizon_matched.csv) · [cobertura y exclusiones](hierarchy_coverage_and_exclusions.csv) · "
                "[sensibilidad al retirar una contribución](hierarchy_sensitivity.csv).", "",
                "## 3. Intervalos y métricas", "",
                "Los intervalos del 80% y 95% son cuantiles empíricos de errores pasados con el mismo horizonte, modelo, serie y escenario. "
                "La calibración usa objetivos distintos de los de selección y evaluación. El filtro temporal exige que cada residuo ya sea elegible en esa decisión. "
                "Los intervalos del mercado usan su error agregado por origen, preservando la dependencia contemporánea de las contribuciones. "
                "Cuando hay menos de seis residuos elegibles se omiten los límites. La cobertura del 95% es especialmente sensible con esta muestra de a lo sumo 12 residuos por horizonte.", "",
                md_row("Serie", "Escenario", "80% observado", "n con intervalo", "95% observado", "n con intervalo", "Pares evaluados"),
                md_row(*(["---"] * 7))])
    for kind in KINDS:
        for scenario in ("reporting_cutoff", "lag_aware"):
            r = final.get((kind, MARKET, scenario), {})
            out.append(md_row(kind, scenario, percent(r.get("coverage_80")), r.get("interval_n_80", 0),
                              percent(r.get("coverage_95")), r.get("interval_n_95", 0), r.get("n", 0)))
    out.extend(["", "Tabla de cobertura para los modelos directos seleccionados. Las coberturas de los métodos jerárquicos están en sus CSV. "
                "El error es pronóstico menos observado. WAPE y sesgo porcentual usan la suma de valores observados absolutos; el denominador debe ser válido. "
                "Sesgo absoluto es el valor absoluto del sesgo medio. Los negativos se conservan. Los orígenes solapados reducen la independencia.", "",
                "[Errores por mes, fecha de decisión y aseguradora](backtest_predictions.csv) · [métricas por horizonte](metrics_by_horizon.csv) · "
                "[cobertura de intervalos](interval_coverage.csv).", "",
                "## 4. Error y volatilidad de aseguradoras", "",
                "La tabla de error compara modelos seleccionados solo dentro de cada serie y sobre la intersección exacta de pares origen–objetivo en evaluación. "
                "Se incluyen hasta tres aseguradoras con mayor MAE del escenario por corte observado. La volatilidad se mide por desviación estándar de las observaciones de cada serie, "
                "y el archivo adicional incluye desviación dividida por la media absoluta. Las longitudes y fechas de cobertura pueden diferir por institución.", "",
                md_row("Serie", "Código", "MAE sobre pares comunes, millones", "n", "Código de mayor volatilidad absoluta (1–3)", "Desviación, millones"),
                md_row(*(["---"] * 6))])
    evaluated = [r for r in tables["backtest_predictions.csv"] if r["scenario"] == "reporting_cutoff"
                 and r["phase"] == "evaluation" and r["code"] != MARKET and r["actual"] is not None
                 and r["model"] == selected[(r["series"], r["code"], r["scenario"])]["model"]]
    for kind in KINDS:
        by_code = {}
        for r in (r for r in evaluated if r["series"] == kind):
            by_code.setdefault(r["code"], {})[(r["origin"], r["target"], r["horizon"])] = r
        keys = set.intersection(*(set(rows) for rows in by_code.values())) if by_code else set()
        rankings = sorted(((code, accuracy(rows[k] for k in sorted(keys))) for code, rows in by_code.items()),
                          key=lambda pair: (-(pair[1]["mae"] or 0), pair[0]))[:3]
        volatility = sorted((r for r in tables["coverage_and_volatility.csv"] if r["series"] == kind and r["code"] != MARKET
                             and r["standard_deviation"] is not None),
                            key=lambda r: -r["standard_deviation"])[:3]
        for i in range(3):
            code, rank = rankings[i] if keys and i < len(rankings) else ("—", {})
            vol = volatility[i] if i < len(volatility) else {}
            out.append(md_row(kind, code, millions(rank.get("mae")), rank.get("n", 0),
                              vol.get("code", "—"), millions(vol.get("standard_deviation"))))
    out += ["", "[Serie por institución, faltantes y volatilidad](coverage_and_volatility.csv) · [métricas seleccionadas](metrics_selected_models.csv).", "",
            "## 5. Octubre de 2026 a abril de 2027", "",
            "Importes en millones. Nacional usa HNL, Extranjera usa la unidad publicada y Combinado usa HNL equivalente provisional. "
            "El escenario de rezago usa la decisión simulada al cierre de septiembre y la última observación mensual permitida por la política original. "
            "Cada CSV conserva nombre, código, origen, último mes elegible, fecha de captura del snapshot, intervalos y estado temporal real.", "",
            md_row("Mes", "Nacional", "Extranjera", "Combinado provisional", "Relación con la fecha de ejecución"),
            md_row(*(["---"] * 5))]
    primary = {(r["target"], r["series"]): r for r in tables["market_forecasts.csv"] if r["scenario"] == "reporting_cutoff"}
    for target in sorted({key[0] for key in primary}):
        outputs = [primary[target, kind] for kind in KINDS]
        out.append(md_row(target, *(millions(r["point"]) for r in outputs), outputs[0]["execution_target_relation"]))
    out.extend(["", "[Mercado con ambos escenarios e intervalos](market_forecasts.csv) · [alternativas directas](direct_market_forecasts.csv) · "
                "[pronósticos individuales por mes](forecasts_by_institution.csv) · [pronósticos jerárquicos](hierarchy_predictions.csv).", "",
                "## 6. Limitaciones e integración", "",
                "- La historia proviene de una versión retenida a septiembre de 2026. El rezago simula elegibilidad y no prueba que los saldos de esa versión fueran los que estaban disponibles en cada fecha histórica.",
                "- Desarrollo usa objetivos de enero de 2022 a marzo de 2023, calibración de julio de 2023 a junio de 2024, confirmación de octubre a diciembre de 2024 y evaluación de abril de 2025 a septiembre de 2026. Las fechas fuera de esas ventanas se purgan del proceso de evaluación.",
                "- Nacional y Extranjera conservan su unidad por separado. El cálculo combinado supone equivalencia y no aplica una conversión. Una serie individual combinada requiere ambos componentes observados. El agregado provisional exige totales completos para los paneles publicados de ambas clases en el mes.",
                "- Un período ya cerrado a la fecha real de ejecución es un ejercicio retrospectivo. La corrida de octubre de 2026 a abril de 2027 permaneció fija al corte del experimento.",
                "- Para integrar V3 al dashboard se necesita un adaptador de artefactos con esquema y hashes, controles para clase y escenario, etiquetas de unidad, cobertura e intervalos faltantes, y una prueba visual con datos reales. La publicación de un total HNL validado requiere confirmación monetaria de la CNBS y criterios de cobertura del mercado.",
                "", "Los resultados corresponden a importes contables mensuales derivados. Los valores negativos, cambios de etiqueta y faltantes quedan en la evidencia. "
                "Los pronósticos y métodos congelados de V1/V2 siguen identificados como estudios separados.", "",
                "## 7. Figuras", "",
                "- [Nacional por institución](figuras/instituciones_nacional.png) · [Extranjera por institución](figuras/instituciones_extranjera.png) · [Combinado provisional por institución](figuras/instituciones_combinado_provisional.png)",
                "- [Evolución de mercado](figuras/evolucion_mercado.png) · [Contribución en septiembre](figuras/contribuciones_septiembre.png)",
                "- [Errores por horizonte](figuras/error_horizonte.png) · [Comparación de enfoques](figuras/comparacion_enfoques.png)",
                "", "[Fichas del experimento](../../README.md) · [Protocolo](../../protocol.json) · [Pruebas](../../pruebas.md) · [Manifiesto](manifest.json)."])
    (folder / "informe.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def plots(folder, tables):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.dates import DateFormatter
    from datetime import date

    figs = folder / "figuras"
    figs.mkdir()
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
    date_of = date.fromisoformat

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(figs / f"{name}.png", bbox_inches="tight")
        plt.close(fig)

    chosen = {(r["series"], r["code"]): r["model"] for r in tables["model_selection.csv"]
              if r["selected"] and r["scenario"] == "reporting_cutoff"}
    real = [r for r in tables["backtest_predictions.csv"] if r["scenario"] == "reporting_cutoff"
            and r["phase"] == "evaluation" and r["model"] == chosen[(r["series"], r["code"])] and r["actual"] is not None]
    for kind, file_slug in zip(KINDS, ("nacional", "extranjera", "combinado_provisional")):
        selected = [r for r in real if r["series"] == kind and r["horizon"] == 1 and r["code"] != MARKET]
        groups = index(selected, ("code",))
        if groups:
            fig, grid = plt.subplots(math.ceil(len(groups) / 3), 3, figsize=(12, 2.5 * math.ceil(len(groups) / 3)), squeeze=False)
            for ax, ((code,), rows) in zip(grid.flat, sorted(groups.items())):
                rows.sort(key=lambda r: r["target"])
                x = [date_of(r["target"]) for r in rows]
                ax.plot(x, [r["actual"] / 1e6 for r in rows], marker="o", ms=2, label="Observado")
                ax.plot(x, [r["point"] / 1e6 for r in rows], marker=".", ls="--", label="Pronóstico")
                ax.set_title(f"{code} · {rows[-1]['institution_name']}", fontsize=8)
                ax.xaxis.set_major_formatter(DateFormatter("%m/%y"))
                ax.grid(alpha=.18)
            for ax in list(grid.flat)[len(groups):]:
                ax.set_visible(False)
            ax = grid.flat[0]
            ax.legend(loc="best", fontsize=7)
            title = "Combinado provisional" if kind == "Combinado" else kind
            fig.suptitle(f"{title} · evaluación a un mes, millones de la unidad de la serie")
            save(fig, f"instituciones_{file_slug}")

    fig, grid = plt.subplots(3, 1, figsize=(10, 8))
    for ax, kind in zip(grid, KINDS):
        hist = [r for r in tables["experimental_observations.csv"] if r["institution_code"] == MARKET and r["report_date"] >= "2022-01-01"]
        field = {"Nacional": "national_monthly", "Extranjera": "foreign_monthly", "Combinado": "paired_provisional"}[kind]
        ax.plot([date_of(r["report_date"]) for r in hist], [float(r[field])/1e6 if r[field] is not None else float("nan") for r in hist], label="Observado")
        rows = [r for r in tables["market_forecasts.csv"] if r["series"] == kind and r["scenario"] == "reporting_cutoff"]
        t = [date_of(r["target"]) for r in rows]
        ax.plot(t, [r["point"]/1e6 if r["point"] is not None else float("nan") for r in rows], "--o", label="Estimación al corte de septiembre")
        for level, alpha in [(95, .12), (80, .20)]:
            lower = [r[f"lower_{level}"]/1e6 if r[f"lower_{level}"] is not None else float("nan") for r in rows]
            upper = [r[f"upper_{level}"]/1e6 if r[f"upper_{level}"] is not None else float("nan") for r in rows]
            ax.fill_between(t, lower, upper, alpha=alpha, color="tab:orange", label=f"Intervalo {level}%")
        labels = {"Nacional": "Nacional · HNL", "Extranjera": "Extranjera · unidad publicada", "Combinado": "Combinado provisional"}
        ax.set_title(labels[kind])
        ax.set_ylabel("Millones")
        ax.legend(loc="upper left", fontsize=7, ncols=2)
        ax.grid(alpha=.17)
    save(fig, "evolucion_mercado")

    fig, grid = plt.subplots(1, 2, figsize=(10, 4))
    obs = [r for r in tables["experimental_observations.csv"] if r["level"] == "institution" and r["report_date"] == "2026-09-30"]
    for ax, (field, title) in zip(grid, [("national_monthly", "Nacional"), ("foreign_monthly", "Extranjera")]):
        data = sorted(((r["institution_code"], float(r[field])/1e6) for r in obs if r[field] is not None), key=lambda pair: pair[1])
        ax.barh([name for name, _ in data], [value for _, value in data], color="#257478")
        ax.set_title(title)
        ax.set_xlabel("Millones de la unidad publicada")
    fig.suptitle("Contribución institucional observada · septiembre de 2026")
    save(fig, "contribuciones_septiembre")

    fig, grid = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax, kind in zip(grid, KINDS):
        for code in sorted({r["code"] for r in real if r["series"] == kind}):
            subset = [r for r in real if r["series"] == kind and r["code"] == code]
            h = list(range(1, 8))
            m = [accuracy(r for r in subset if r["horizon"] == i)["mae"] for i in h]
            ax.plot(h, [v/1e6 if v is not None else float("nan") for v in m], label=code, lw=2 if code == MARKET else .9)
        ax.set_title(kind)
        ax.set_xlabel("Horizonte desde el origen")
        ax.set_ylabel("MAE, millones")
        ax.legend(fontsize=6, ncols=2)
    save(fig, "error_horizonte")

    fig, grid = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, scenario in zip(grid, ("reporting_cutoff", "lag_aware")):
        rows = [r for r in tables["hierarchy_metrics_by_horizon_matched.csv"] if r["code"] == MARKET and r["phase"] == "evaluation"
                and r["series"] == "Nacional" and r["scenario"] == scenario]
        for (method,), sample in index(rows, ("method",)).items():
            sample.sort(key=lambda r: r["horizon"])
            ax.plot([r["horizon"] for r in sample], [r["mae"]/1e6 for r in sample], marker="o", label=method)
        if rows:
            ax.legend(fontsize=7)
        ax.set_title(scenario)
        ax.set_xlabel("Horizonte")
        ax.set_ylabel("MAE Nacional, millones HNL")
    save(fig, "comparacion_enfoques")
