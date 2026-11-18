"""Generate the Spanish report and scientific figures from the evaluated CSV rows."""
from collections import Counter, defaultdict
from math import isclose

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

LABELS = dict(empirical="Original", conformal="Conformal temporal", block_bootstrap="Bootstrap por bloques",
              adaptive="Escalamiento adaptativo")
SCENARIOS = ("reporting_cutoff", "lag_aware")


def market(rows, **criteria):
    return [r for r in rows if r["series"] == "Nacional" and r["code"] == "MERCADO"
            and all(r[k] == v for k, v in criteria.items())]


def pct(value):
    return "—" if value is None else f"{100*value:.1f}%"


def millions(value):
    return "—" if value is None else f"{value/1e6:.2f}"


def report(path, overview, matched, diagnostics, gates, dependence, checks):
    lines = ["# Calibración de intervalos de Forecast V3", "",
             "Corte de observaciones al 30 de septiembre de 2026. Importes contables mensuales de Vehículos Automotores.",
             "", "## Mercado Nacional", "",
             f"Se verificaron {checks:,} filas de conteos, coberturas y amplitudes contra los artefactos congelados.",
             "", "| Escenario | Nominal | Método y muestra | Pares con intervalo | Meses | Cobertura | Amplitud media, millones HNL | Winkler, millones HNL |",
             "|---|---:|---|---:|---:|---:|---:|---:|"]
    findings = []
    for scenario in SCENARIOS:
        original = market(overview, phase="evaluation", footprint="original_exact", horizon=0, scenario=scenario)
        common = market(matched, phase="evaluation", comparison="all_available_methods", horizon=0, scenario=scenario)
        for r in original + common:
            foot = "muestra original" if r in original else "pares comunes"
            lines.append(f"| {scenario} | {r['level']}% | {LABELS[r['method']]} ({foot}) | {r['n_intervals']} | "
                         f"{r['target_months']} | {pct(r['coverage'])} | {millions(r['mean_width'])} | {millions(r['score'])} |")
        common = [r for r in common if r["n_intervals"] and r["level"] == 80]
        if common:
            base = next(r for r in common if r["method"] == "empirical")
            closest = min(abs(r["coverage_error_pp"]) for r in common)
            near = [LABELS[r["method"]] for r in common
                    if isclose(abs(r["coverage_error_pp"]), closest, abs_tol=1e-9)]
            best = min(r["score"] for r in common)
            lowest = [LABELS[r["method"]] for r in common if isclose(r["score"], best, abs_tol=1e-6)]
            horizons = sorted({r["horizon"] for r in market(matched, phase="evaluation", level=80,
                               comparison="all_available_methods", scenario=scenario, method="conformal")
                               if r["horizon"] and r["n_intervals"]})
            highest = max(common, key=lambda r: r["coverage"])
            changes = ", ".join(f"{LABELS[r['method']]} {100*(r['mean_width']/base['mean_width']-1):+.1f}%"
                                for r in common if r["method"] != "empirical")
            findings.append(f"- **{scenario}**. {LABELS[highest['method']]} alcanzó la mayor cobertura "
                            f"({pct(highest['coverage'])}). Menor distancia al 80% en {', '.join(near)}. "
                            f"Menor Winkler en {', '.join(lowest)}. Los {base['n_intervals']} pares comunes corresponden "
                            f"a los horizontes {', '.join(map(str,horizons))}. Cambios de amplitud media "
                            f"frente al original de {changes}.")
    lines.extend(["", *findings, "", "### Horizonte y dependencia", "",
                  "El remuestreo descriptivo conserva juntos los horizontes del mismo mes objetivo. Los bloques "
                  "preservan parte de la dependencia entre meses. Con 18 meses, los rangos son exploratorios. "
                  "El CSV de dependencia también incluye solo H1 y las diferencias de Winkler emparejadas.", "",
                  "| Escenario | Nivel | Cobertura original H1 / H7 | Bloques de 3 meses | Bloques de 6 meses |",
                  "|---|---:|---|---|---|"])
    for scenario in SCENARIOS:
        for level in (80, 95):
            by_h = {r["horizon"]:r for r in market(overview, phase="evaluation", footprint="original_exact",
                                                  scenario=scenario, level=level)}
            intervals = market(dependence, method="empirical", scope="ALL_HORIZONS", scenario=scenario, level=level)
            ranges = {r["block"]:f"{pct(r['coverage_lower'])} a {pct(r['coverage_upper'])}" for r in intervals}
            lines.append(f"| {scenario} | {level}% | {pct(by_h[1]['coverage'])} / {pct(by_h[7]['coverage'])} | "
                         f"{ranges.get(3, '—')} | {ranges.get(6, '—')} |")
    lines.extend(["", "## Mercado Extranjera y Combinado", "",
                  "Solo pares con observación y cohorte institucional completa e igual a la del origen. "
                  "Cada método usa todos sus intervalos disponibles en esta tabla. Las comparaciones entre "
                  "métodos sobre pares idénticos figuran en el CSV emparejado.", "",
                  "| Serie | Escenario | Nominal | Método | Pares con intervalo / elegibles | Cobertura |",
                  "|---|---|---:|---|---:|---:|"])
    for r in overview:
        if (r["code"] == "MERCADO" and r["series"] != "Nacional" and r["phase"] == "evaluation"
                and r["footprint"] == "all_comparable" and not r["horizon"] and r["n_intervals"]):
            lines.append(f"| {r['series']} | {r['scenario']} | {r['level']}% | {LABELS[r['method']]} | "
                         f"{r['n_intervals']} / {r['n_eligible']} | {pct(r['coverage'])} |")
    lines.extend(["", "## Aseguradoras", "",
                  "Denominador de códigos elegibles con pares observados. Cada horizonte tiene su propia disponibilidad.",
                  "", "| Serie | Escenario | Códigos con algún intervalo alternativo al 80% | Elegibles sin ninguno |",
                  "|---|---|---:|---|"])
    for series in ("Nacional", "Extranjera", "Combinado"):
        for scenario in SCENARIOS:
            rows = [r for r in overview if r["series"] == series and r["scenario"] == scenario
                    and r["code"] != "MERCADO" and r["phase"] == "evaluation" and not r["horizon"]
                    and r["level"] == 80 and r["footprint"] == "all_comparable"]
            codes = {r["code"] for r in rows if r["n_eligible"]}
            viable = {r["code"] for r in rows if r["method"] != "empirical" and r["n_intervals"]}
            lines.append(f"| {series} | {scenario} | {len(viable)} / {len(codes)} | "
                         f"{', '.join(sorted(codes-viable)) or 'Ninguno'} |")
    gate_count = Counter(r["confirmation_status"] for r in gates)
    maximum = max(r["max_original_calibration"] for r in diagnostics)
    n95 = sum(r["n_intervals"] for r in overview if r["footprint"]=="all_comparable" and r["phase"]=="evaluation"
              and not r["horizon"] and r["level"]==95 and r["method"]!="empirical")
    lines.extend(["", f"Las alternativas produjeron **{n95:,}** intervalos evaluables al 95%. El máximo fue de "
                  f"**{maximum} residuos** por horizonte y grupo. Al 95% equivalen a solo "
                  f"{maximum*.025:.2f} observaciones esperadas en cada cola. El rango conformal finito exige "
                  "19 residuos como mínimo. Para las alternativas empíricas se predeclararon 40.", "",
                  "## Interpretación y decisión", "",
                  "Con tan pocos residuos los cuantiles extremos dependen de las observaciones más grandes. "
                  "Un cambio de nivel o dispersión de los errores entre calibración y evaluación puede elevar "
                  "la frecuencia de cruces. Los datos miden esos cruces y la sensibilidad a observaciones "
                  "individuales, pero la cobertura por sí sola no permite atribuir una causa.", "",
                  f"La regla predeclarada admitió **{gate_count['PASSED_EXPLORATORY_GATE']} de {len(gates)}** "
                  "combinaciones para seguimiento exploratorio. Se conserva el original como referencia para "
                  "decisiones. Para señales tempranas hacen falta más errores extremos observables, validación "
                  "prospectiva en snapshots fechados, monitoreo de cambios de volatilidad y composición, y "
                  "umbrales coherentes con el costo de falsas alertas y omisiones.", "",
                  "La disponibilidad de CNBS es simulada. Extranjera conserva la unidad publicada sin confirmar. "
                  "Combinado conserva el estado PROVISIONAL_HNL_EQUIVALENT. El mercado directo usa residuos "
                  "propios y refleja la dependencia que ya contienen los importes agregados.", "",
                  "## Archivos", "",
                  "- [Métricas y disponibilidad](metrics.csv) y [comparaciones emparejadas](matched_metrics.csv).",
                  "- [Límites y observaciones](interval_predictions.csv) y [confirmación](confirmation_gate.csv).",
                  "- [Tamaños](settings_and_sample.csv), [sensibilidad](tail_sensitivity.csv) y [dependencia](dependence.csv).",
                  "- [Gráficos](figures/) y [manifiesto](manifest.json).", ""])
    (path/"informe.md").write_text("\n".join(lines), encoding="utf-8")


def figures(path, overview, matched, records, sensitivity):
    folder = path/"figures"
    folder.mkdir()
    colors = dict(zip(LABELS, ("#124568", "#008370", "#aa5a01", "#8b3a78")))
    plt.rcParams.update({"axes.spines.top":False, "axes.spines.right":False})

    def save(fig, name, title):
        fig.suptitle("Mercado Nacional · " + title)
        fig.savefig(folder/(name+".png"), dpi=145)
        plt.close(fig)

    common = market(matched, phase="evaluation", comparison="all_available_methods", level=80)
    summaries = [r for r in common if not r["horizon"] and r["coverage"] is not None]
    for key, name, title, unit, factor in (
        ("coverage", "cobertura", "Cobertura al 80% sobre pares comunes", "%", 100),
        ("mean_width", "amplitud", "Amplitud al 80% sobre pares comunes", "Millones HNL", 1e-6),
        ("score", "winkler", "Winkler al 80% sobre pares comunes", "Millones HNL", 1e-6),
    ):
        fig, axes = plt.subplots(1, 2, figsize=(12, 4), layout="constrained")
        for ax, scenario in zip(axes, SCENARIOS):
            sample = [r for r in summaries if r["scenario"] == scenario]
            ax.bar([LABELS[r["method"]] for r in sample], [factor*r[key] for r in sample],
                   color=[colors[r["method"]] for r in sample])
            ax.tick_params(axis="x", labelrotation=17)
            ax.set(title=scenario, ylabel=unit)
            if key == "coverage":
                ax.axhline(80, color="#555555", linestyle="--")
                ax.set_ylim(0, 100)
        save(fig, name, title)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True, layout="constrained")
    for ax, scenario in zip(axes, SCENARIOS):
        for method, color in colors.items():
            rows = sorted((r for r in common if r["scenario"]==scenario and r["method"]==method
                           and r["horizon"] and r["coverage"] is not None), key=lambda r:r["horizon"])
            if rows:
                ax.plot([r["horizon"] for r in rows], [100*r["coverage"] for r in rows], marker="o",
                        label=LABELS[method], color=color)
        ax.axhline(80, linestyle="--", color="#555555")
        ax.set(title=scenario, xlabel="Horizonte (meses)", xticks=range(1,8), ylim=(0,100))
    axes[0].set_ylabel("Cobertura (%)")
    axes[0].legend(fontsize=8)
    save(fig, "horizontes", "Cobertura al 80% por horizonte")

    actuals = [r for r in market(records, phase="evaluation", method="empirical", level=80)
               if r["actual"] is not None and r["lower"] is not None]
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), layout="constrained", sharex=True)
    for ax, scenario in zip(axes, SCENARIOS):
        by_month = defaultdict(list)
        for r in actuals:
            if r["scenario"] == scenario:
                by_month[r["target"]].append(r)
        dates = sorted(by_month)
        for field, label, color, crosses in (("upper","Sobre el límite","#aa5a01",lambda a,b:a>b),
                                             ("lower","Bajo el límite","#124568",lambda a,b:a<b)):
            ax.plot(dates, [sum(crosses(r["actual"],r[field]) for r in by_month[d]) for d in dates],
                    marker="o", color=color, label=label)
        ax.set(title=scenario, ylabel="Cruces entre 7 horizontes")
        ax.legend(fontsize=8)
    axes[-1].tick_params(axis="x", rotation=55)
    save(fig, "violaciones", "Violaciones del intervalo original al 80%")

    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    for level, color in ((80,"#124568"), (95,"#aa5a01")):
        rows = market(sensitivity, nominal=level)
        ax.scatter([r["calibration_n"] for r in rows], [r["max_endpoint_shift"]/1e6 for r in rows],
                   label=f"{level}%", color=color, alpha=.55)
    ax.set(xlabel="Residuos elegibles", ylabel="Mayor cambio de un límite, millones HNL")
    ax.legend()
    save(fig, "sensibilidad", "Sensibilidad al retirar un residuo")

    fig, axes = plt.subplots(2, 1, figsize=(10, 6), layout="constrained", sharex=True)
    for ax, scenario in zip(axes, SCENARIOS):
        rows = sorted((r for r in actuals if r["horizon"]==1 and r["scenario"]==scenario), key=lambda r:r["target"])
        dates = [r["target"] for r in rows]
        ax.fill_between(dates, [r["lower"]/1e6 for r in rows], [r["upper"]/1e6 for r in rows],
                        color="#d1e9f2", label="Original 80%")
        ax.plot(dates, [r["point"]/1e6 for r in rows], linestyle="--", color="#124568", label="Punto congelado")
        ax.plot(dates, [r["actual"]/1e6 for r in rows], marker="o", color="#aa5a01", label="Observado")
        ax.set(title=scenario, ylabel="Millones HNL")
        ax.legend(fontsize=8)
    axes[-1].tick_params(axis="x", rotation=55)
    save(fig, "intervalos_historicos", "Histórico evaluado a un mes")
