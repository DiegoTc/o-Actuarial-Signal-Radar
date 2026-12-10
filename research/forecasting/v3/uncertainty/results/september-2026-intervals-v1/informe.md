# Calibración de intervalos de Forecast V3

Corte de observaciones al 30 de septiembre de 2026. Importes contables mensuales de Vehículos Automotores.

## Mercado Nacional

Se verificaron 2,702 filas de conteos, coberturas y amplitudes contra los artefactos congelados.

| Escenario | Nominal | Método y muestra | Pares con intervalo | Meses | Cobertura | Amplitud media, millones HNL | Winkler, millones HNL |
|---|---:|---|---:|---:|---:|---:|---:|
| reporting_cutoff | 80% | Original (muestra original) | 126 | 18 | 69.0% | 22.14 | 50.34 |
| reporting_cutoff | 95% | Original (muestra original) | 126 | 18 | 75.4% | 26.84 | 113.22 |
| reporting_cutoff | 80% | Original (pares comunes) | 90 | 18 | 77.8% | 22.83 | 46.76 |
| reporting_cutoff | 80% | Conformal temporal (pares comunes) | 90 | 18 | 86.7% | 32.42 | 50.59 |
| reporting_cutoff | 80% | Bootstrap por bloques (pares comunes) | 90 | 18 | 77.8% | 22.73 | 46.77 |
| reporting_cutoff | 80% | Escalamiento adaptativo (pares comunes) | 90 | 18 | 82.2% | 29.73 | 47.77 |
| lag_aware | 80% | Original (muestra original) | 126 | 18 | 64.3% | 22.27 | 52.55 |
| lag_aware | 95% | Original (muestra original) | 126 | 18 | 73.0% | 27.11 | 112.88 |
| lag_aware | 80% | Original (pares comunes) | 90 | 18 | 72.2% | 22.73 | 48.26 |
| lag_aware | 80% | Conformal temporal (pares comunes) | 90 | 18 | 88.9% | 42.21 | 59.08 |
| lag_aware | 80% | Bootstrap por bloques (pares comunes) | 90 | 18 | 72.2% | 22.73 | 48.26 |
| lag_aware | 80% | Escalamiento adaptativo (pares comunes) | 90 | 18 | 70.0% | 25.52 | 49.25 |

- **reporting_cutoff**. Conformal temporal alcanzó la mayor cobertura (86.7%). Menor distancia al 80% en Original, Bootstrap por bloques, Escalamiento adaptativo. Menor Winkler en Original. Los 90 pares comunes corresponden a los horizontes 1, 2, 3, 4, 5. Cambios de amplitud media frente al original de Conformal temporal +42.0%, Bootstrap por bloques -0.4%, Escalamiento adaptativo +30.2%.
- **lag_aware**. Conformal temporal alcanzó la mayor cobertura (88.9%). Menor distancia al 80% en Original, Bootstrap por bloques. Menor Winkler en Original, Bootstrap por bloques. Los 90 pares comunes corresponden a los horizontes 1, 2, 3, 4, 5. Cambios de amplitud media frente al original de Conformal temporal +85.7%, Bootstrap por bloques +0.0%, Escalamiento adaptativo +12.3%.

### Horizonte y dependencia

El remuestreo descriptivo conserva juntos los horizontes del mismo mes objetivo. Los bloques preservan parte de la dependencia entre meses. Con 18 meses, los rangos son exploratorios. El CSV de dependencia también incluye solo H1 y las diferencias de Winkler emparejadas.

| Escenario | Nivel | Cobertura original H1 / H7 | Bloques de 3 meses | Bloques de 6 meses |
|---|---:|---|---|---|
| reporting_cutoff | 80% | 77.8% / 16.7% | 39.7% a 85.7% | 38.9% a 90.5% |
| reporting_cutoff | 95% | 88.9% / 33.3% | 51.6% a 89.7% | 48.4% a 92.9% |
| lag_aware | 80% | 77.8% / 16.7% | 37.3% a 80.2% | 32.5% a 86.5% |
| lag_aware | 95% | 77.8% / 38.9% | 46.8% a 90.5% | 42.1% a 92.9% |

## Mercado Extranjera y Combinado

Solo pares con observación y cohorte institucional completa e igual a la del origen. Cada método usa todos sus intervalos disponibles en esta tabla. Las comparaciones entre métodos sobre pares idénticos figuran en el CSV emparejado.

| Serie | Escenario | Nominal | Método | Pares con intervalo / elegibles | Cobertura |
|---|---|---:|---|---:|---:|
| Combinado | lag_aware | 80% | Original | 51 / 119 | 45.1% |
| Combinado | lag_aware | 95% | Original | 51 / 119 | 62.7% |
| Combinado | reporting_cutoff | 80% | Original | 18 / 116 | 77.8% |
| Combinado | reporting_cutoff | 95% | Original | 18 / 116 | 100.0% |
| Extranjera | lag_aware | 80% | Original | 51 / 119 | 39.2% |
| Extranjera | lag_aware | 95% | Original | 51 / 119 | 41.2% |
| Extranjera | reporting_cutoff | 80% | Original | 17 / 119 | 41.2% |
| Extranjera | reporting_cutoff | 95% | Original | 17 / 119 | 41.2% |

## Aseguradoras

Denominador de códigos elegibles con pares observados. Cada horizonte tiene su propia disponibilidad.

| Serie | Escenario | Códigos con algún intervalo alternativo al 80% | Elegibles sin ninguno |
|---|---|---:|---|
| Nacional | reporting_cutoff | 11 / 11 | Ninguno |
| Nacional | lag_aware | 10 / 11 | 0618 |
| Extranjera | reporting_cutoff | 4 / 5 | 0609 |
| Extranjera | lag_aware | 3 / 5 | 0609, 0618 |
| Combinado | reporting_cutoff | 4 / 5 | 0609 |
| Combinado | lag_aware | 3 / 5 | 0609, 0618 |

Las alternativas produjeron **0** intervalos evaluables al 95%. El máximo fue de **12 residuos** por horizonte y grupo. Al 95% equivalen a solo 0.30 observaciones esperadas en cada cola. El rango conformal finito exige 19 residuos como mínimo. Para las alternativas empíricas se predeclararon 40.

## Interpretación y decisión

Con tan pocos residuos los cuantiles extremos dependen de las observaciones más grandes. Un cambio de nivel o dispersión de los errores entre calibración y evaluación puede elevar la frecuencia de cruces. Los datos miden esos cruces y la sensibilidad a observaciones individuales, pero la cobertura por sí sola no permite atribuir una causa.

La regla predeclarada admitió **0 de 270** combinaciones para seguimiento exploratorio. Se conserva el original como referencia para decisiones. Para señales tempranas hacen falta más errores extremos observables, validación prospectiva en snapshots fechados, monitoreo de cambios de volatilidad y composición, y umbrales coherentes con el costo de falsas alertas y omisiones.

La disponibilidad de CNBS es simulada. Extranjera conserva la unidad publicada sin confirmar. Combinado conserva el estado PROVISIONAL_HNL_EQUIVALENT. El mercado directo usa residuos propios y refleja la dependencia que ya contienen los importes agregados.

## Archivos

- [Métricas y disponibilidad](metrics.csv) y [comparaciones emparejadas](matched_metrics.csv).
- [Límites y observaciones](interval_predictions.csv) y [confirmación](confirmation_gate.csv).
- [Tamaños](settings_and_sample.csv), [sensibilidad](tail_sensitivity.csv) y [dependencia](dependence.csv).
- [Gráficos](figures/) y [manifiesto](manifest.json).
