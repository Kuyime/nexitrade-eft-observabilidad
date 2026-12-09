# Justificación de Arquitectura, Observabilidad y FinOps — NexiTrade SpA

## 1. Contexto del Negocio y Problema Operativo

**NexiTrade SpA** opera una plataforma transaccional del rubro **Fintech** orientada a la ejecución (`/api/trade`) y liquidación (`/api/settle`) de órdenes bursátiles en tiempo real. El caso de negocio evidencia incidentes previos de degradación por fallas de resolución DNS y fuga de recursos que escalaron a errores HTTP `5xx`, generando un impacto post-mortem estimado de **USD 83.200 por incidente** (**USD 249.600/año** considerando 3 incidentes anuales).

Para mitigar este riesgo se fijaron los siguientes compromisos de confiabilidad:

* **SLO (Service Level Objective):** Disponibilidad >= 99,00% (tasa de error `5xx` <= 1,00%; presupuesto de error mensual de 432 minutos) y latencia p95 <= 1,5 s.
* **SLA (Service Level Agreement):** Disponibilidad comprometida con clientes >= 98,00% y tasa de conversión de órdenes >= 88,0%.

---

## 2. Diseño de la Arquitectura Híbrida de Observabilidad

La solución desplegada en AWS (`us-east-1`, cuenta `742991672081`, instancia EC2 `t3.small` `i-02b082d1f7e276c8d`) combina un stack **Open Source** para telemetría de alta frecuencia con servicios **nativos de AWS** para trazabilidad de logs, alertamiento externo y gobierno de costos:

| Componente | Rol en la Arquitectura | Justificación Técnica |
| :--- | :--- | :--- |
| **Prometheus (`v2.45.0`)** | Recolección *pull* de métricas en tiempo real (`/metrics` en `localhost:8000`) | Permite *scraping* de alta resolución sin costo por métrica personalizada para vigilar señales de infraestructura (`process_fds_open`, `process_cpu_usage_percent`, `network_dns_resolution_ms`, histogramas de latencia) y negocio (`business_transactions_total`). |
| **Grafana (`10.0.3`)** | Capa unificada de visualización y alertamiento visual (3 tableros + 1 regla SLO) | Consolida en una sola interfaz dos fuentes heterogéneas (**Prometheus** y **Amazon CloudWatch**) separando vistas por audiencia: equipo técnico (Infraestructura) y gerencia (Negocio y Costos/Pérdidas). |
| **Amazon CloudWatch Agent** | Recolección de métricas de SO (`SRELab/EC2`) y envío de logs JSON (`sre_transactions.log`) | Cubre la brecha de visibilidad nativa de EC2 (que solo expone CPU/red del hipervisor) aportando memoria RAM (`mem_used_percent`) y disco raíz (`used_percent`), además de ingestar logs estructurados hacia `/sre-lab/transacciones`. |
| **CloudWatch Logs + Filtro Métrico** | Conversión determinística de logs de error en series de tiempo (`SRELab/Incidente`) | El filtro `errores-5xx-eft` con patrón `{ $.level = "ERROR" }` transforma cada fallo de aplicación en `EventosIncidente`, reteniendo logs por **7 días** para equilibrar auditoría y costo de almacenamiento. |
| **CloudWatch Alarms + Amazon SNS** | Detección automatizada y notificación fuera de banda (`Alertas-Criticas-SRE`) | Garantiza la entrega de alertas críticas por correo electrónico incluso si el tablero visual no está siendo observado activamente, reduciendo drásticamente el MTTD (*Mean Time to Detect*). |

### Seguridad y Principio de Mínimo Privilegio

* **Acceso restringido por IP:** El Security Group limita los puertos `22` (SSH), `3000` (Grafana) y `9090` (Prometheus) exclusivamente a la IPv4 pública autorizada (`/32`), evitando exposición a `0.0.0.0/0`.
* **Autenticación sin llaves estáticas:** La instancia opera mediante IAM Instance Profile (`LabRole`), permitiendo que AWS CLI, CloudWatch Agent y el Data Source de Grafana autentiquen con credenciales temporales sin almacenar *Access Keys* en disco ni en el repositorio.

---

## 3. Fundamentación Matemática de Umbrales y Alertas

Todos los umbrales fueron derivados directamente del SLO y de la línea base operativa:

1. **Alarma Operativa CloudWatch (`alarma-errores-incidente-eft`):**
   * **Cálculo:** Bajo carga nominal del simulador (20 req/s = 1.200 req/min), el límite del SLO de 99,00% permite a lo sumo un 1,00% de fallas, equivalente exactamente a **12 eventos ERROR/min**.
   * **Configuración:** `EventosIncidente >= 12` (estadística `Sum`, período `60 s`, `1` período de evaluación, `treat-missing-data = notBreaching`).
   * **Validación en incidente:** La alarma transitó `OK -> ALARM` al detectar **66 eventos/min** a las `2026-12-08 02:01:00 UTC` (alcanzando un pico de **436 eventos/min**), disparando el correo oficial de Amazon SNS a las `02:02:37 UTC`.

2. **Alerta Visual en Grafana (`Alerta-Errores-5xx-SLO-NexiTrade`):**
   * **Consulta PromQL:**
     `sum by (rubro) (rate(http_requests_total{rubro="Fintech", status_code=~"5.."}[5m])) / sum by (rubro) (rate(http_requests_total{rubro="Fintech"}[5m]))`
   * **Umbral y anti-ruido:** Condición `IS ABOVE 0.01` (1%), evaluación cada `1m` con período de confirmación (*Pending*) de `2m` para filtrar micro-picos transitorios. Durante el incidente alcanzó **`0.31021` (31,02%)** y pasó a estado **`Firing`**.

---

## 4. Análisis FinOps, Gobierno de Costos y ROI

### 4.1 Distribución del Gasto Cloud (Período de 13 días — `FinOpsLab/Costos`)

El gasto total observado del rubro Fintech alcanzó **USD 1.699,69**, distribuido en **USD 1.481,29 en Producción (87,15%)** y **USD 218,40 en Desarrollo (12,85%)** (proyección mensual estimada de **~USD 3.922/mes**):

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

### 4.2 Detección de Anomalía y Umbral de Presupuesto (`alarma-costo-eft`)

* **Concentración del gasto:** **ECS** representa el **36,90%** del costo productivo (USD 546,60), con un gasto diario promedio de **USD 42,05/día** (`1,752 × 24`).
* **Anomalía detectada:** El 27 de noviembre el consumo de ECS en Producción registró un pico de **USD 9,012/h** (casi el doble del límite estadístico `Media + 3σ = USD 4,596/h`), superando los **USD 60/día**.
* **Umbral justificado:** Se configuró `alarma-costo-eft` sobre `ECS / Produccion / sa-east-1` en **`UnblendedCost > 50 USD/día`** (`Sum`, período `86400 s`). Este corte se ubica ~19% sobre la media diaria normal para absorber variaciones hábiles legítimas sin falsos positivos, alertando oportunamente cualquier desvío anómalo hacia Amazon SNS.

### 4.3 Gobierno por Etiquetado y Optimización de Ambientes

* **Taxonomía de Tags aplicada:** Todos los recursos aprovisionados en AWS (EC2, Security Group, Log Group `/sre-lab/transacciones`, tópico SNS y ambas alarmas de CloudWatch) fueron etiquetados con `Project=ADY1103-EFT`, `Rubro=Fintech`, `Environment=Produccion` y `Owner=EnzoSoto`, habilitando trazabilidad de *showback/chargeback*.
* **Optimización en Desarrollo:** El análisis horario de Desarrollo (USD 218,40 en 13 días, ~USD 504/mes) muestra ciclos claros de uso en horario hábil con consumo residual nocturno y de fin de semana. Automatizar el apagado o escalado a cero de tareas ECS y recursos no productivos fuera de ventana laboral (12 h/día hábiles + fines de semana, ~64% del tiempo) permite proyectar un **ahorro del 40% al 55% en Desarrollo (~USD 200–275/mes)**.
* **Retorno de Inversión (ROI) de la Observabilidad:** Mantener este stack híbrido (instancia `t3.small` ~USD 15/mes + CloudWatch con retención acotada a 7 días) cuesta menos del **0,1%** del impacto de un solo incidente mayor (**USD 83.200**). Reducir el tiempo de detección de horas a menos de 2 minutos paga la arquitectura completa en el primer incidente evitado o contenido.