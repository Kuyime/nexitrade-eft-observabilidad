# Observabilidad Integral y Gobierno FinOps — NexiTrade SpA

**Asignatura:** Monitoreo y Observabilidad (ADY1103) — Evaluación Final Transversal (EFT)  
**Institución:** Duoc UC  
**Autor:** Enzo Soto Ramírez  
**Caso de Estudio:** NexiTrade SpA (Rubro Fintech)  
**Infraestructura AWS:** Región `us-east-1` · Cuenta `742991672081` · Instancia EC2 `t3.small` (`i-02b082d1f7e276c8d`)

---

## Declaración de Uso de Inteligencia Artificial

En cumplimiento con las normas de la evaluación, se declara el uso de herramientas de Inteligencia Artificial generativa durante el desarrollo de este proyecto:

* **Herramienta utilizada:** Google Gemini.
* **Propósito específico:** Apoyo en la revisión de sintaxis y documentación comentada de archivos de configuración (`docker-compose.yml`, `prometheus.yml` y tabla de claves de `agente.json`), verificación de filtros de logs en CloudWatch y consultas PromQL, validación de cálculos de umbrales basados en SLO/SLA, y auditoría de estructura del informe frente a la pauta oficial. Toda la infraestructura en AWS, ejecución de simulaciones, recolección de evidencias y pruebas de incidente fueron realizadas y verificadas directamente por el autor en AWS Learner Lab.
* **Prompts representativos utilizados:**
  * *"¿Cómo filtrar en CloudWatch Logs los eventos JSON de error sin error de sintaxis y alinear la ventana horaria con el disparo de SNS?"*
  * *"Revisa mis capturas de trazabilidad y verifica que la estadística y el período de la métrica personalizada coincidan con la alarma."*
  * *"Comenta línea por línea mis archivos `docker-compose.yml` y `prometheus.yml` sin modificar la configuración desplegada."*
  * *"Haz un checklist comparando mi repositorio y `README.md` contra la pauta de evaluación y la guía oficial de la EFT."*

---

## 1. Introducción

**NexiTrade SpA** es una empresa del rubro **Fintech** que opera una plataforma transaccional de ejecución (`/api/trade`) y liquidación (`/api/settle`) de órdenes bursátiles en tiempo real. Dada la naturaleza financiera del negocio, la disponibilidad continua y la baja latencia son críticas para preservar la confianza de los usuarios y evitar pérdidas económicas directas por órdenes fallidas o rechazadas.

---

## 2. Planteamiento del Problema

De acuerdo con el informe **Post-Mortem** del caso de estudio, la plataforma sufrió incidentes críticos de Nivel 1 originados por degradación en la resolución DNS y fuga progresiva de descriptores de archivo (*file descriptors*), lo que derivó en agotamiento de recursos, aumento sostenido de latencia y errores HTTP `5xx` (`500`/`503`). La ausencia de monitoreo correlacionado provocó ceguera operativa y tiempos de detección prolongados, con un impacto estimado de **USD 83.200 por incidente** (**USD 249.600 anuales** proyectando 3 incidentes al año).

Durante la simulación controlada del incidente (`Normal -> Incidente -> Recuperación` mediante `config/escenario_eft.json`), se evidenció la afectación directa de los siguientes acuerdos e indicadores de nivel de servicio:

| Compromiso | Indicador | Meta Comprometida | Comportamiento Observado en el Incidente | Estado |
| :--- | :--- | :---: | :--- | :---: |
| **SLO Disponibilidad** | Tasa de errores HTTP `5xx` | ≤ 1,00% (Disp. ≥ 99,00%) | Escaló hasta **31,02%** en la alerta de Grafana (y picos de **436 ERROR/min** en CloudWatch) | Incumplido |
| **SLO Latencia** | Latencia percentil 95 (`p95`) | ≤ 1,5 s | Degradación abrupta en `/api/trade` y `/api/settle` asociada a latencia DNS | Incumplido |
| **SLA Comercial** | Disponibilidad y Conversión | Disp. ≥ 98,00% / Conv. ≥ 88,0% | Caída severa de órdenes exitosas e incremento de mermas operativas | Incumplido |

---

## 3. Objetivos de la Observabilidad

1. **Eliminar la ceguera operativa:** Integrar métricas de infraestructura (EC2 y proceso), aplicación, logs estructurados y costos en una arquitectura híbrida unificada.
2. **Reducir el MTTD (*Mean Time to Detect*) a menos de 2 minutos:** Implementar alertas matemáticas basadas en el SLO (`1%` de errores `5xx`) con notificación automática externa vía Amazon SNS.
3. **Asegurar trazabilidad auditable extremo a extremo:** Vincular cada evento de error en el log JSON con su filtro métrico, métrica personalizada, alarma en AWS y correo recibido por soporte.
4. **Habilitar gobierno FinOps:** Categorizar recursos mediante etiquetas (*tags*), detectar anomalías de consumo en servicios cloud (ECS) y justificar financieramente la inversión en observabilidad frente al riesgo del post-mortem.

---

## 4. Desarrollo de la Solución

### Arquitectura Integral de la Solución

```text
Simulador de incidente EFT (simulador_incidente_eft.py)
   ├─► /metrics (localhost:8000) ──► Prometheus (:9090) ──► Grafana (:3000)
   │                                   ├─ Dashboard Infraestructura (Técnico)
   │                                   ├─ Dashboard Negocio (Ejecutivo)
   │                                   ├─ Dashboard Costos y Pérdidas ◄── CloudWatch (FinOpsLab/Costos)
   │                                   └─ Alerta visual SLO (Firing > 1%)
   ├─► sre_transactions.log ──► CloudWatch Agent ──► Log Group /sre-lab/transacciones (7d)
   │                               ├─► Filtro métrico (errores-5xx-eft) ──► SRELab/Incidente ──► Alarma ──► SNS Email
   │                               └─► Dashboard Unificado CloudWatch (Logs Insights)
   └─► put_metric_data (--cloudwatch) ──► SRELab/BusinessAPI

Instancia EC2 (t3.small) ──► CPU nativa (AWS/EC2) + RAM/Disco (CloudWatch Agent, SRELab/EC2) ──► CloudWatch ──► Grafana
Inyector FinOps (inyector_telemetria_finops.py) ──► CloudWatch (FinOpsLab/Costos) ──► Alarma Costo ECS (> USD 50/día)
```

La arquitectura combina **Prometheus (`v2.45.0`) + Grafana (`10.0.3`)** en Docker (`network_mode: host`) para recolección *pull* de alta frecuencia (`15s`) sin costo por métrica personalizada, junto con **Amazon CloudWatch y Amazon SNS** para centralizar métricas de sistema operativo (RAM y disco raíz), auditar logs JSON y garantizar alertas fuera de banda. La seguridad aplica el principio de mínimo privilegio mediante un Security Group restringido por IP fija (`/32`) en los puertos `22`, `3000` y `9090`, y autenticación sin llaves estáticas a través del IAM Instance Profile (`LabRole`).

### Estructura del Repositorio y Configuraciones

```text
nexitrade-eft-observabilidad/
├── README.md                          # Informe técnico ejecutivo completo
├── justificacion-arquitectura.md      # Justificación detallada de arquitectura, umbrales y FinOps
├── .gitignore                         # Excluye claves .pem, logs y entornos virtuales
├── config/
│   ├── docker-compose.yml             # Stack Prometheus + Grafana comentado línea por línea
│   ├── prometheus.yml                 # Jobs de scraping comentados línea por línea
│   ├── agente.json                    # Configuración Amazon CloudWatch Agent (documentada en tabla)
│   └── escenario_eft.json             # Perfil de simulación (Normal -> Incidente -> Recuperación)
└── evidencias/
    ├── prometheus/                    # Targets UP y 4 consultas PromQL del incidente
    ├── dashboards/                    # 3 Dashboards Grafana + Dashboard Unificado CloudWatch + video
    ├── alertas/                       # Regla Grafana Firing + Alarma CloudWatch + Correo SNS
    ├── trazabilidad/                  # Cadena completa numerada de 6 pasos (Log JSON -> SNS Email)
    └── costos/                        # Alarma FinOps ECS, serie Desarrollo y resumen de 13 días
```

* **[`config/docker-compose.yml`](config/docker-compose.yml):** Despliega `prom/prometheus:v2.45.0` (retención TSDB de `15d`) y `grafana/grafana:10.0.3` con `network_mode: host`, volúmenes persistentes (`prometheus_data`, `grafana_data`) y política `restart: unless-stopped`, comentado línea por línea.
* **[`config/prometheus.yml`](config/prometheus.yml):** Configura `scrape_interval` y `evaluation_interval` en `15s` sobre los jobs `prometheus` (`localhost:9090`) y `simulador_negocio` (`localhost:8000/metrics`), comentado línea por línea.
* **[`config/agente.json`](config/agente.json):** Configura el Amazon CloudWatch Agent para extraer RAM, disco raíz y logs JSON. Dado que el formato JSON no admite comentarios internos, cada clave se documenta en la siguiente tabla:

| Clave JSON | Valor Configurado | Función y Lógica Técnica |
| :--- | :--- | :--- |
| `agent.metrics_collection_interval` | `60` | Define el intervalo global de recolección de métricas de sistema operativo en 60 segundos. |
| `agent.run_as_user` | `"root"` | Ejecuta el agente con privilegios suficientes para leer estadísticas del sistema y el archivo de logs. |
| `metrics.namespace` | `"SRELab/EC2"` | Espacio de nombres personalizado en CloudWatch que separa las métricas de SO de las nativas de `AWS/EC2`. |
| `metrics.append_dimensions.InstanceId` | `"${aws:InstanceId}"` | Adjunta dinámicamente el ID de la EC2 (`i-02b082d1f7e276c8d`) para filtrar y correlacionar por instancia. |
| `metrics.metrics_collected.mem.measurement` | `["mem_used_percent"]` | Extrae el porcentaje de memoria RAM utilizada (no expuesto por defecto por el hipervisor EC2). |
| `metrics.metrics_collected.disk.measurement` | `["used_percent"]` | Extrae el porcentaje de ocupación del almacenamiento del volumen raíz. |
| `metrics.metrics_collected.disk.resources` | `["/"]` | Restringe el monitoreo de disco al punto de montaje raíz `/` para evitar ruido de sistemas de archivos virtuales. |
| `logs...collect_list[].file_path` | `.../sre_transactions.log` | Ruta absoluta del archivo donde el simulador escribe los eventos transaccionales en formato JSON. |
| `logs...collect_list[].log_group_name` | `"/sre-lab/transacciones"` | Grupo de registros destino en CloudWatch Logs sobre el cual operan Logs Insights y el filtro métrico. |
| `logs...collect_list[].log_stream_name` | `"{instance_id}"` | Nombra automáticamente el flujo de logs con el ID de la instancia para identificar el origen exacto. |
| `logs...collect_list[].retention_in_days` | `7` | Política FinOps de retención a 7 días para equilibrar auditoría de incidentes y control de costos de almacenamiento. |

---

### 4.1 Métricas de Infraestructura (EC2, Prometheus y PromQL)

La visibilidad de infraestructura se compone de dos planos complementarios:
* **Nivel instancia EC2 (AWS CloudWatch):** La utilización de CPU del hipervisor proviene del namespace nativo `AWS/EC2`, mientras que la memoria RAM (`mem_used_percent`) y la ocupación de disco raíz (`used_percent` en `/`) se recolectan cada `60s` mediante el CloudWatch Agent hacia `SRELab/EC2`.
* **Nivel proceso y aplicación (Prometheus):** El simulador (`simulador_incidente_eft.py`) actúa como *exporter* propio exponiendo métricas en `localhost:8000/metrics`, recolectadas por Prometheus cada `15s`.

#### Estado de Targets en Prometheus (`UP`)
![Targets UP en Prometheus](evidencias/prometheus/Captura%20de%20pantalla%202026-12-07%20225926.png)

#### Consultas PromQL Optimizadas durante el Incidente

1. **Volumen de tráfico HTTP segmentado por código de estado y endpoint:**
```promql
http_requests_total
```

2. **Detección de fuga de descriptores de archivo (`file descriptors`):**
```promql
max by (rubro) (max_over_time(process_fds_open{rubro="Fintech"}[5m]))
```

3. **Latencia percentil 95 (`p95`) por endpoint frente al SLO (≤ 1,5 s):**
```promql
histogram_quantile(0.95, sum by (le, endpoint) (rate(http_request_duration_seconds_bucket{rubro="Fintech"}[5m])))
```

4. **Latencia de resolución DNS (causa raíz del incidente):**
```promql
max by (rubro) (network_dns_resolution_ms{rubro="Fintech"})
```

![Consulta PromQL 1](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213322.png)
![Consulta PromQL 2](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213355.png)
![Consulta PromQL 3](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213415.png)
![Consulta PromQL 4](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213436.png)

---

### 4.2 Instrumentación, Logs y Trazabilidad Completa en AWS

El simulador `simulador_incidente_eft.py` genera tres flujos simultáneos: métricas HTTP en `/metrics` para Prometheus, registros JSON estructurados (`timestamp`, `level`, `status_code`, `endpoint`, `duration_ms`, `business_data`) en `sre_transactions.log` enviados por el CloudWatch Agent hacia `/sre-lab/transacciones`, y métricas de negocio publicadas vía `put_metric_data` (`--cloudwatch`) hacia `SRELab/BusinessAPI`. Por su parte, `inyector_telemetria_finops.py` inyecta la serie histórica de 13 días en `FinOpsLab/Costos`.

#### Dashboard Unificado en AWS CloudWatch (`NexiTrade-Dashboard-Unificado-EFT`)
Centraliza la consulta de **CloudWatch Logs Insights**, el estado en vivo de `alarma-errores-incidente-eft`, la serie `SRELab/Incidente / EventosIncidente` con su umbral en `12` y la telemetría transaccional de `SRELab/BusinessAPI` (`/api/trade` y `/api/settle`):

![Dashboard Unificado CloudWatch](evidencias/dashboards/NexiTrade-Dashboard-Unificado-EFT.png)

#### Trazabilidad Completa de Incidente (6 Eslabones · Ventana `2026-12-08 01:55 - 02:15 UTC`)

| Paso | Eslabón de Trazabilidad | Detalle Verificado |
| :---: | :--- | :--- |
| **01** | Evento JSON de aplicación | Registro `"level": "ERROR"`, `"status_code": 503`, `"/api/settle"` a las `02:00:54 UTC` |
| **02** | Ingesta en CloudWatch Logs | Grupo `/sre-lab/transacciones` (retención 1 semana), stream `i-02b082d1f7e276c8d` |
| **03** | Filtro Métrico | `errores-5xx-eft` con patrón `{ $.level = "ERROR" }` → `SRELab/Incidente / EventosIncidente` |
| **04** | Métrica Personalizada | Serie `EventosIncidente` (`Sum`, `1 min`) escalando de `66` (`02:01 UTC`) a pico de `436` eventos/min |
| **05** | Alarma CloudWatch | `alarma-errores-incidente-eft` (`>= 12`) en estado `ALARM` entre `02:02` y `02:13 UTC` |
| **06** | Notificación Amazon SNS | Correo oficial `OK -> ALARM` recibido en `en.sotor@duocuc.cl` a las `02:02:37 UTC` (`66.0 >= 12.0`) |

**01 · Evento JSON `ERROR` en CloudWatch Logs**
![01 Evento Log](evidencias/trazabilidad/01_evento_log.png)

**02 · Log Group `/sre-lab/transacciones` y Stream de la EC2**
![02 Log Group](evidencias/trazabilidad/02_evento_log.png)

**03 · Filtro Métrico `errores-5xx-eft`**
![03 Filtro Métrico](evidencias/trazabilidad/03_evento_log.png)

**04 · Métrica Personalizada `SRELab/Incidente / EventosIncidente`**
![04 Métrica Personalizada](evidencias/trazabilidad/04_evento_log.png)

**05 · Alarma Operativa `alarma-errores-incidente-eft`**
![05 Alarma CloudWatch](evidencias/trazabilidad/05_evento_log.png)

**06 · Correo Real Recibido vía Amazon SNS**
![06 Correo SNS](evidencias/trazabilidad/06_correo_sns.png)

---

### 4.3 Alarmas, Notificaciones y Umbrales

#### Diferencia entre Métrica, Umbral y SLO
* **Métrica:** Medición cuantitativa recolectada a lo largo del tiempo (ej. `http_requests_total`, `EventosIncidente`, `UnblendedCost`).
* **SLO (*Service Level Objective*):** Meta interna de confiabilidad definida para proteger el acuerdo comercial (en NexiTrade: disponibilidad ≥ 99,00%, es decir, errores `5xx` ≤ 1,00% y latencia `p95` ≤ 1,5 s).
* **Umbral (*Threshold*):** Valor numérico límite evaluado sobre una métrica para disparar una alerta en el punto exacto en que se compromete el SLO.

#### Fundamentación Matemática de los Umbrales
* **Alarma Operativa CloudWatch (`alarma-errores-incidente-eft`):** En régimen normal el simulador procesa `20 req/s = 1.200 req/min`. El `1,00%` máximo de errores permitido por el SLO de `99%` equivale exactamente a **`12 eventos ERROR/min`**. Se configuró `EventosIncidente >= 12` (`Sum`, período `60 s`, `1` punto de evaluación, `treat-missing-data = notBreaching`), detectando el incidente en **66 eventos/min** (`02:01 UTC`) y enviando la notificación por correo SNS `Alertas-Criticas-SRE` a las `02:02:37 UTC`.
* **Alerta Visual en Grafana (`Alerta-Errores-5xx-SLO-NexiTrade`):** Evalúa el ratio PromQL de errores `5xx` sobre tráfico total (`sum by (rubro) (rate(http_requests_total{rubro="Fintech", status_code=~"5.."}[5m])) / sum by (rubro) (rate(http_requests_total{rubro="Fintech"}[5m]))`) con condición **`IS ABOVE 0.01`** (`1%`), evaluación cada `1m` y período *Pending* de `2m` para filtrar micro-picos transitorios. Durante el incidente alcanzó **`0.31021` (31,02%)** transitando a estado **`Firing`**.

![Alerta Grafana Firing Lista](evidencias/alertas/Captura%20de%20pantalla%202026-12-07%20231011.png)
![Alerta Grafana Firing Detalle](evidencias/alertas/Captura%20de%20pantalla%202026-12-07%20231102.png)
![Alerta Grafana PromQL y Umbral](evidencias/alertas/Captura%20de%20pantalla%202026-12-07%20231122.png)

---

### 4.4 Estrategia FinOps y Gobierno de Costos

> **Nota de entorno:** AWS Academy Learner Lab no habilita el acceso a *AWS Billing* ni *Cost Explorer*; por lo tanto, el análisis financiero es de carácter teórico y se fundamenta en la telemetría inyectada en `FinOpsLab/Costos` (13 días) y en precios públicos de referencia de AWS.

#### Dimensiones de Costo Analizadas
* **Tiempo:** Distribución horaria y diaria durante 13 días por un total de **USD 1.699,69** (proyección mensual estimada de **~USD 3.922/mes**), diferenciando picos laborales del evento anómalo del 27 de noviembre (**USD 9,012/h** en ECS).
* **Producto (Servicio):** Concentración del gasto productivo (**USD 1.481,29**) en **ECS** (**USD 546,60** · 36,90%), seguido de **DynamoDB** (**USD 289,28**) y **ElastiCache** (**USD 230,74**).
* **Región y Ambiente:** Separación de costos de operación productiva en `sa-east-1` (87,15%) frente a **Desarrollo** (**USD 218,40** · 12,85%), sumado al stack de observabilidad desplegado en `us-east-1` (`t3.small`).

#### Distribución del Gasto Cloud (13 días — `FinOpsLab/Costos`)

| Servicio AWS | Producción (USD) | Media/h Prod | P99/h Prod | Máx/h Prod | Media+3σ Prod | Desarrollo (USD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **ECS** | **546,60** | 1,752 | 5,965 | **9,012** | 4,596 | 82,11 |
| **DynamoDB** | 289,28 | 0,927 | 1,915 | 2,160 | 2,134 | 56,88 |
| **ElastiCache** | 230,74 | 0,740 | 1,452 | 1,708 | 1,639 | 45,51 |
| **Lambda** | 168,61 | 0,540 | 1,137 | 1,221 | 1,206 | 9,28 |
| **APIGateway** | 143,59 | 0,460 | 0,963 | 1,058 | 1,066 | 7,03 |
| **CloudWatch** | 56,79 | 0,182 | 0,378 | 0,423 | 0,416 | 15,33 |
| **SQS** | 45,68 | 0,146 | 0,300 | 0,316 | 0,332 | 2,27 |
| **Total** | **1.481,29** | — | — | — | — | **218,40** |

#### Etiquetado (*Tagging*), Umbral Presupuestario, Optimización y ROI
* **Taxonomía de Etiquetado:** Todos los recursos AWS desplegados que admiten etiquetas (instancia EC2 `i-02b082d1f7e276c8d`, Security Group, Log Group `/sre-lab/transacciones`, tópico SNS `Alertas-Criticas-SRE` y alarmas CloudWatch) fueron etiquetados con `Project=ADY1103-EFT`, `Rubro=Fintech`, `Environment=Produccion` y `Owner=EnzoSoto`. Los elementos internos que no admiten etiquetas individuales en CloudWatch (filtros métricos y widgets del dashboard) heredan la atribución de su Log Group y cuenta.
* **Umbral de Presupuesto (`alarma-costo-eft`):** Ante la anomalía de ECS del 27 de noviembre (**USD 9,012/h**, casi el doble de `Media + 3σ = USD 4,596/h`, superando USD 60/día), se configuró `alarma-costo-eft` en **`UnblendedCost > USD 50/día`** sobre `ECS / Produccion / sa-east-1` (`Sum`, `86400 s`). Este límite se ubica ~19% sobre la media diaria normal (**USD 42,05/día**) para absorber variaciones hábiles legítimas sin falsos positivos.
* **Medida de Optimización y Ahorro Estimado:** El perfil horario de **Desarrollo** (**USD 218,40** en 13 días, ~**USD 504/mes**) muestra actividad concentrada en horario hábil con consumo residual nocturno y de fin de semana. Automatizar el apagado o escalado a cero de tareas ECS y recursos no productivos fuera de jornada laboral (12 h/día hábiles + fines de semana, ~64% del tiempo) proyecta un **ahorro del 40% al 55% en Desarrollo (~USD 200–275/mes)**.
* **Proyección Costo-Beneficio (ROI):** Operar el stack completo de observabilidad (`t3.small` ~**USD 15/mes** + CloudWatch Logs con retención acotada a 7 días) cuesta menos del **0,1%** del impacto de un solo incidente mayor (**USD 83.200**, o **USD 249.600/año**), recuperando la inversión en el primer incidente contenido.

**Resumen Oficial de Telemetría FinOps**
![Resumen FinOps](evidencias/costos/resumen_finops.png)

**Alarma de Presupuesto Diario (`alarma-costo-eft` > USD 50/día)**
![Alarma Costo ECS](evidencias/costos/alarma_costo_ecs.png)

**Perfil Horario en Desarrollo (Oportunidad de Apagado Fuera de Horario Laboral)**
![Costos Desarrollo](evidencias/costos/costos_desarrollo.png)

---

### 4.5 Evidencias Dinámicas y Dashboards de Grafana

* **Video demostrativo en tiempo real de los dashboards reaccionando al incidente:** [Ver grabación (`2026-12-08 21-23-27.mp4`)](evidencias/dashboards/2026-12-08%2021-23-27.mp4)

#### Grafana — Infraestructura (Vista Técnica)
![Dashboard Infraestructura](evidencias/dashboards/NexiTrade%20-%20Infraestructura%20%28Técnico%29.png)

#### Grafana — Negocio (Vista Ejecutiva)
![Dashboard Negocio](evidencias/dashboards/NexiTrade%20-%20Negocio%20%28Ejecutivo%29.png)

#### Grafana — Costos y Pérdidas (Vista Ejecutiva · 14 días)
![Dashboard Costos y Pérdidas](evidencias/dashboards/NexiTrade%20-%20Costos%20y%20Pérdidas%20%28Ejecutivo%29.png)

---

### 4.6 Cumplimiento de Requisitos Mínimos de los Dashboards

| Dashboard | Paneles y Visualizaciones | Lenguaje / Audiencia | Elocuencia y Semaforización (SLA/SLO) |
| :--- | :--- | :--- | :--- |
| **Infraestructura (Grafana)** | >3 paneles (series de tiempo, medidores/estadísticas) combinando Prometheus y CloudWatch | Técnico (equipo SRE / Infraestructura) | Títulos claros, ejes con unidades (`%`, `s`, `ms`, FDs) y colores dinámicos en latencia `p95` (> 1,5 s en rojo) y uso de recursos |
| **Negocio (Grafana)** | >3 paneles (estadísticas, medidores y series temporales de órdenes y errores) | Ejecutivo (Gerencia de Operaciones) | Unidades en `%` y conteo de órdenes; semaforización verde/amarillo/rojo ligada al SLA de conversión (≥ 88%) y SLO `5xx` (≤ 1%) |
| **Costos y Pérdidas (Grafana)** | >3 paneles (acumulado, barras/series diarias de `FinOpsLab/Costos` y mermas en vivo) | Ejecutivo / Financiero (FinOps) | Expresado en `USD` con umbral de alerta en **USD 50/día** sobre ECS y referencia del impacto post-mortem (**USD 83.200**) |
| **Unificado (CloudWatch)** | 4 widgets (tabla Logs Insights, estado de alarma, serie `EventosIncidente` y `SRELab/BusinessAPI`) | Técnico / Auditoría AWS | Ejes con unidades, línea de umbral visible en `12 ERROR/min` y transición cromática automática de estado `OK -> ALARM` |

---

### 4.7 Justificación de la Arquitectura y Correlación entre Capas

La solución desplegada demuestra que las tres capas de monitoreo son estrictamente interdependientes: el incidente se origina en la capa de **infraestructura** (alza en `network_dns_resolution_ms` y fuga sostenida de `process_fds_open` en el proceso), se propaga de inmediato a la capa de **aplicación y negocio** (aumento de latencia `p95 > 1,5 s`, salto de errores HTTP `503`/`5xx` al 31,02% y caída abrupta de la tasa de conversión en `/api/trade` y `/api/settle`), y culmina en un **impacto financiero directo** (mermas operativas por incidente de hasta **USD 83.200** y riesgo de sobrecostos por reintentos o escalado anómalo en ECS como el pico observado de **USD 9,012/h**). Correlacionar estas tres dimensiones en una sola arquitectura híbrida permite aislar la causa raíz técnica antes de que escale a una pérdida económica mayor. El desarrollo completo de decisiones técnicas y financieras se encuentra en [`justificacion-arquitectura.md`](justificacion-arquitectura.md).

---

## 5. Conclusiones

La implementación de esta arquitectura híbrida de observabilidad permitió pasar de una operación reactiva con ceguera técnica a un sistema auditable y de alerta temprana. Frente a un incidente equivalente al descrito en el Post-Mortem, el modelo implementado habría detectado el quiebre del SLO de `99%` en **menos de 2 minutos** (evidenciado en la trazabilidad real entre el primer error `503` a las `02:00:54 UTC` y el correo SNS recibido a las `02:02:37 UTC`), permitiendo al equipo SRE aislar de inmediato la degradación DNS y la fuga de descriptores desde Prometheus, Grafana y CloudWatch Logs Insights. Finalmente, integrar disciplina FinOps —mediante etiquetado estándar, retención acotada (`7d` en Logs y `15d` en Prometheus), alarma presupuestaria en ECS y optimización de horarios en Desarrollo— convierte la observabilidad en una inversión de alto retorno que resguarda simultáneamente la continuidad operacional y el presupuesto cloud de NexiTrade SpA.