# Observabilidad Integral y Gobierno FinOps — NexiTrade SpA

**Asignatura:** Monitoreo y Observabilidad (ADY1103) — Evaluación Final Transversal (EFT)  
**Institución:** Duoc UC  
**Autor:** Enzo Soto Ramírez  
**Caso de Estudio:** NexiTrade SpA (Rubro Fintech)  
**Infraestructura AWS:** Región `us-east-1` · Cuenta `742991672081` · Instancia EC2 `t3.small` (`i-02b082d1f7e276c8d`)

---

## 1. Resumen Ejecutivo

Este repositorio documenta la implementación de una arquitectura híbrida de observabilidad y control FinOps para **NexiTrade SpA**, plataforma Fintech de ejecución (`/api/trade`) y liquidación (`/api/settle`) de órdenes bursátiles. La solución integra **Prometheus + Grafana** (en Docker sobre EC2) con **Amazon CloudWatch (Agent, Logs, Metric Filters, Alarms, Dashboards)** y **Amazon SNS** para detectar en menos de 2 minutos incidentes de resolución DNS y errores HTTP `5xx` cuyo impacto post-mortem asciende a **USD 83.200 por incidente** (**USD 249.600/año**).

* **SLO de Disponibilidad:** >= 99,00% (errores `5xx` <= 1,00%) y latencia p95 <= 1,5 s.
* **SLA Comprometido:** Disponibilidad >= 98,00% y tasa de conversión de órdenes >= 88,0%.
* **Análisis Técnico Completo:** Revisar [`justificacion-arquitectura.md`](justificacion-arquitectura.md).

---

## 2. Estructura del Repositorio

```text
nexitrade-eft-observabilidad/
├── README.md
├── justificacion-arquitectura.md
├── .gitignore
├── config/
│   ├── docker-compose.yml       # Stack Prometheus + Grafana comentado línea por línea
│   ├── prometheus.yml           # Jobs de scraping comentados línea por línea
│   ├── agente.json              # Configuración Amazon CloudWatch Agent (RAM, Disco, Logs JSON)
│   └── escenario_eft.json       # Perfil de simulación de incidente (Normal -> Incidente -> Recuperación)
└── evidencias/
    ├── prometheus/              # Targets UP y consultas PromQL del incidente
    ├── dashboards/              # 3 Dashboards Grafana + Dashboard Unificado CloudWatch + video
    ├── alertas/                 # Regla Grafana en estado Firing (PromQL + umbral 0.01)
    ├── trazabilidad/            # Cadena completa de 6 pasos (Log JSON -> SNS Email)
    └── costos/                  # Alarma FinOps ECS, serie Desarrollo y resumen de 13 días
```

---

## 3. Configuración del Stack (Resumen)

* **[`config/docker-compose.yml`](config/docker-compose.yml):** Despliega `prom/prometheus:v2.45.0` (retención TSDB de `15d`) y `grafana/grafana:10.0.3` con `network_mode: host`, volúmenes persistentes y reinicio automático `unless-stopped`.
* **[`config/prometheus.yml`](config/prometheus.yml):** Recolecta métricas cada `15s` desde `prometheus` (`localhost:9090`) y `simulador_negocio` (`localhost:8000/metrics`).
* **[`config/agente.json`](config/agente.json):** Recolecta `mem_used_percent` y `used_percent` (`/`) cada `60s` hacia el namespace `SRELab/EC2` (con dimensión `InstanceId`) e ingesta `sre_transactions.log` en `/sre-lab/transacciones` con retención de **7 días**.
* **Etiquetado FinOps:** Todos los recursos AWS (EC2, Security Group, Log Group, tópico SNS y alarmas) fueron etiquetados con `Project=ADY1103-EFT`, `Rubro=Fintech`, `Environment=Produccion` y `Owner=EnzoSoto`.

---

## 4. Evidencias de Prometheus y Consultas PromQL

### Estado de Targets (`UP`)

![Targets UP en Prometheus](evidencias/prometheus/Captura%20de%20pantalla%202026-12-07%20225926.png)

### Consultas PromQL durante el Incidente

Se ejecutaron consultas sobre tráfico HTTP (`http_requests_total`), fuga de descriptores de archivo (`process_fds_open`), latencia p95 por endpoint (`histogram_quantile`) y latencia de resolución DNS (`network_dns_resolution_ms`):

![Consulta PromQL 1](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213322.png)
![Consulta PromQL 2](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213355.png)
![Consulta PromQL 3](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213415.png)
![Consulta PromQL 4](evidencias/prometheus/Captura%20de%20pantalla%202026-12-08%20213436.png)

---

## 5. Dashboards Unificados (Grafana y CloudWatch)

* **Video de demostración en vivo durante el incidente:** [Ver grabación de dashboards reaccionando (`2026-12-08 21-23-27.mp4`)](evidencias/dashboards/2026-12-08%2021-23-27.mp4)

### 5.1 Grafana — Infraestructura (Vista Técnica)
Integra métricas de aplicación desde **Prometheus** (CPU del proceso, FDs abiertos, latencia p95 por endpoint, hilos) con métricas de infraestructura desde **CloudWatch** (`AWS/EC2` CPU y `SRELab/EC2` Memoria RAM y Disco `/`):

![Dashboard Infraestructura](evidencias/dashboards/NexiTrade%20-%20Infraestructura%20%28Técnico%29.png)

### 5.2 Grafana — Negocio (Vista Ejecutiva)
Traduce el incidente a lenguaje gerencial mediante volumen de órdenes (`intentadas`, `exitosas`, `mermas`), tasa de conversión frente al SLA (>= 88%) y tasa de errores `5xx` frente al SLO (<= 1%):

![Dashboard Negocio](evidencias/dashboards/NexiTrade%20-%20Negocio%20%28Ejecutivo%29.png)

### 5.3 Grafana — Costos y Pérdidas (Vista Ejecutiva · 14 días)
Cruza el gasto acumulado en CloudWatch (`FinOpsLab/Costos`, total **USD 1.699,69**) y la fluctuación diaria frente al umbral de **USD 50/día** en ECS con las mermas en vivo y la referencia post-mortem de **USD 83.200**:

![Dashboard Costos y Pérdidas](evidencias/dashboards/NexiTrade%20-%20Costos%20y%20Pérdidas%20%28Ejecutivo%29.png)

### 5.4 AWS CloudWatch — Dashboard Unificado (`NexiTrade-Dashboard-Unificado-EFT`)
Consolida consulta de CloudWatch Logs Insights, estado en vivo de `alarma-errores-incidente-eft`, serie `SRELab/Incidente / EventosIncidente` con umbral en `12` y telemetría de negocio `SRELab/BusinessAPI` (`/api/trade` y `/api/settle`):

![Dashboard Unificado CloudWatch](evidencias/dashboards/NexiTrade-Dashboard-Unificado-EFT.png)

---

## 6. Alertamiento en Grafana y CloudWatch

### Alerta Visual SLO en Grafana (`Alerta-Errores-5xx-SLO-NexiTrade`)
Configurada con evaluación cada `1m`, período de confirmación (*Pending*) de `2m` y umbral `IS ABOVE 0.01` (1% SLO). Durante el incidente registró **`0.31021` (31,02%)** transitando a **`Firing`**:

![Alerta Grafana Firing Lista](evidencias/alertas/Captura%20de%20pantalla%202026-12-07%20231011.png)
![Alerta Grafana Firing Detalle](evidencias/alertas/Captura%20de%20pantalla%202026-12-07%20231102.png)
![Alerta Grafana PromQL y Umbral](evidencias/alertas/Captura%20de%20pantalla%202026-12-07%20231122.png)

---

## 7. Trazabilidad Completa de Incidente (6 Eslabones)

Cadena auditable de extremo a extremo verificada en la ventana `2026-12-08 01:55 - 02:15 UTC`:

| Paso | Eslabón de Trazabilidad | Detalle Verificado |
| :---: | :--- | :--- |
| **01** | Evento JSON de aplicación | Registro `"level": "ERROR"`, `"status_code": 503`, `"/api/settle"` a las `02:00:54 UTC` |
| **02** | Ingesta en CloudWatch Logs | Grupo `/sre-lab/transacciones` (retención 1 semana), stream `i-02b082d1f7e276c8d` |
| **03** | Filtro Métrico | `errores-5xx-eft` con patrón `{ $.level = "ERROR" }` -> `SRELab/Incidente / EventosIncidente` |
| **04** | Métrica Personalizada | Serie `EventosIncidente` (`Sum`, `1 min`) escalando de `66` (`02:01 UTC`) a pico de `436` eventos/min |
| **05** | Alarma CloudWatch | `alarma-errores-incidente-eft` (`>= 12`) en estado `ALARM` entre `02:02` y `02:13 UTC` |
| **06** | Notificación Amazon SNS | Correo oficial `OK -> ALARM` recibido en `en.sotor@duocuc.cl` a las `02:02:37 UTC` (`66.0 >= 12.0`) |

#### 01 · Evento JSON `ERROR` en CloudWatch Logs
![01 Evento Log](evidencias/trazabilidad/01_evento_log.png)

#### 02 · Log Group `/sre-lab/transacciones` y Stream de la EC2
![02 Log Group](evidencias/trazabilidad/02_evento_log.png)

#### 03 · Filtro Métrico `errores-5xx-eft`
![03 Filtro Métrico](evidencias/trazabilidad/03_evento_log.png)

#### 04 · Métrica Personalizada `SRELab/Incidente / EventosIncidente`
![04 Métrica Personalizada](evidencias/trazabilidad/04_evento_log.png)

#### 05 · Alarma Operativa `alarma-errores-incidente-eft`
![05 Alarma CloudWatch](evidencias/trazabilidad/05_evento_log.png)

#### 06 · Correo Real Recibido vía Amazon SNS
![06 Correo SNS](evidencias/trazabilidad/06_correo_sns.png)

---

## 8. Gobierno FinOps y Control de Costos

En la ventana de 13 días el gasto total registrado fue de **USD 1.699,69** (**USD 1.481,29** en Producción y **USD 218,40** en Desarrollo), identificando a **ECS** como principal generador de gasto (**USD 546,60**, 36,9% de Producción) con una anomalía de **USD 9,012/h** (superando `Media + 3σ = USD 4,596/h`). Se estableció la alarma presupuestaria `alarma-costo-eft` en **USD 50/día** sobre ECS Producción (`sa-east-1`).

### Resumen Oficial de Telemetría FinOps
![Resumen FinOps](evidencias/costos/resumen_finops.png)

### Alarma de Presupuesto Diario (`alarma-costo-eft` > USD 50/día)
![Alarma Costo ECS](evidencias/costos/alarma_costo_ecs.png)

### Perfil Horario en Desarrollo (Oportunidad de Apagado Fuera de Horario Laboral)
![Costos Desarrollo](evidencias/costos/costos_desarrollo.png)