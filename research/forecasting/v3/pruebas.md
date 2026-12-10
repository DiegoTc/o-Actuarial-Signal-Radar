# Validación de la entrega V3

| Ejecución | Resultado |
|---|---|
| Suite de pronósticos, robustez, monitoreo y V3 en Python 3.12 | **137 aprobadas**, incluidas las **6 pruebas nuevas** de V3. Se registraron 36 avisos deprecados de Matplotlib/NumPy en el monitoreo existente. |
| Suite base en Docker, con sus artefactos históricos de prueba montados en solo lectura | **313 aprobadas**. |
| Verificación del snapshot original del 3 de octubre | **Aprobada** contra el registro y el manifiesto de origen. |
| Verificación del monitoreo congelado, V1, V2 y evidencia suplementaria | **Aprobada** con el verificador existente. |
| Segunda ejecución V3 desde los mismos tres snapshots | Los **8 archivos** de salida fueron idénticos byte por byte. |
| Revisión independiente con Decimal a precisión de 120 dígitos | **105 meses × 2 clases** conciliados contra el panel por institución. Se confirmó que `combined_monthly_HNL` está vacío. |
| Verificación documental | Las copias de evidencia concuerdan por SHA-256 con los recibos originales. Los hashes de los insumos retenidos y de la salida publicada también se verificaron. |

Las pruebas nuevas cubren enero y el reinicio contable anual, diferencias exactas por clase, conservación de negativos y nombres, códigos no fusionados, meses faltantes, predecesores inválidos o duplicados, agregación en octubre con un fixture, integridad de los recibos, ausencia de un agregado HNL validado y conciliación del snapshot oficial de septiembre. Los datos de pruebas se usan solo en memoria o en directorios temporales.

La suite base requiere los artefactos históricos ignorados por Git en `data/processed`. Se montaron desde la copia original en solo lectura. La verificación de V1/V2 y los resultados de producción quedan fuera del directorio de salida de V3.
