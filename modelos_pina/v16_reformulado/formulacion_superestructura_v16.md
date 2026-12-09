# Formulación Formal de la Superestructura Reformulada (`v16`)

## 1. Principios de Diseño Físico y Regulatorio (`v16`)
1. **Barrera dura de inocuidad alimentaria (Cero hojas en alimentos):** El jugo de hojas de piña **no puede** alimentar la línea de vino, vinagre ni harina alimenticia (`hjv` eliminado estructuralmente). Las hojas se destinan exclusivamente a rutas industriales/biotecnológicas y energéticas reales (etanol industrial, ácido cítrico, goma xantana, concentrado `RO 20 °Brix` para hub regional, biogás/CHP y caldera de biomasa).
2. **Identidad 100% piña (Cero panela añadida):** Se elimina por completo la suplementación con panela (`az = 0`). Toda la acidez del vinagre (`>= 5.00% w/v AcOH`) proviene exclusivamente de azúcares del fruto (pulpa, cáscara y corazón).
3. **Aprovechamiento integral del fruto (`45 / 30 / 10 / 15`):**
   - **Pulpa (`45%`):** jugo clarificado (`87%` en peso, `0.8208 m³/t`) → vino embotellado `8.33% v/v` (`750 mL`, Ley 1816 Art. 20 = `5,065 COP/bot`) o desvío a vinagre (`80.19 kg AcOH/m³`).
   - **Cáscara (`30%`):** prensado con agua (`57.8%` jugo, `42.2%` torta) o cal `0.1%` (`65.0%` jugo efectivo, `31.6%` torta). Jugo (`104 g/kg` azúcar → `45.90 kg AcOH/t`) hacia bromelaína opcional y vinagre 100% fruto (o excedente unidireccional hacia plataforma industrial). Torta hacia harina de fibra (`10%` humedad).
   - **Corazón (`10%` — integrado en `v16`):** prensado (`60.0%` jugo, `40.0%` torta). Jugo (`115 g/kg` azúcar fermentable → `53.58 kg AcOH/t`) hacia bromelaína opcional (mayor actividad proteolítica) y vinagre 100% fruto (o excedente unidireccional hacia plataforma industrial). Torta (`18%` MS → `0.20 t harina/t torta`) hacia harina de fibra.
   - **Corona (`15%`):** caldera de biomasa (`2,033.5 MJ/t` prensada al `50%` humedad) o compostaje (`30,000 COP/t`).
4. **Cero especialidades especulativas:** Se eliminan por completo `W1`, `V1`, `V2/V3` y Bag-in-Box. El vinagre 100% fruto (`5%`) se ofrece en dos formatos comerciales reales y verificables: **a granel B2B (`2,200 COP/L`)** y **embotellado comercial `500 mL` (`6,800 COP/L` fábrica, `1,600 COP/L` empaque PET/tapa/etiqueta/caja)**.
5. **Flete fluvial/terrestre obligatorio en todos los productos:** Todo producto comercial que sale de Bajo Atrato asume costo de flete (`250 COP/L` líquidos y `250 COP/kg` sólidos en caso base; barrido `0 / 250 / 450 COP/L`; `120 COP/kg` concentrado `RO` en barcaza a granel).

---

## 2. Catálogo Discreto de Procesos (`26` Unidades + `3` Auxiliares Fijos)

- **Tren de fruto y vino (`11`):** `Frente` (`1–10 t/h`), `Prensa` compartida (`1–5 t/h`, 3 modos: pulpa/cáscara/corazón con limpieza `1 h`), `Decantadora` (`no, 1–3 t/h`), `Prensa cáscara` (`no, 1–3 t/h`), `Prensa corazón` (`no, 0.5–2 t/h`), `Clarificación` (`MF 5–40 m²` / `Flotación 0.5–4 m³/h` / `Centrífuga 1–4 m³/h`), `MF lías` (`no, 5–20 m²`), `Estabilización` (`SO2` / `HTST` / `UHPH`), `Bodega vino P-206` (`no, 2–10×10 m³`), `Almacén de mosto` (`10–400 m³`), `Embotelladora vino` (`no, 500–4,000 bot/h`) + `Tanques vino 90 d` (`no, 25–600 m³`).
- **Tren de fibra, bromelaína y vinagre (`7`):** `Pretratamiento cáscara` (`agua` / `cal 0.1%`), `Enzima bromelaína` (`no`, `Carr+SD`, `Carr+Lyo`, `UF` sobre jugo de corazón + cáscara), `Secador + molino` (`no, 50–800 kg agua/h`), `Bodega jugos fruto P-401` (`no, 2–8×10 m³`), `Acetificador P-404` (`no, 5–40 m³`), `Embotelladora vinagre` (`no, 500–4,000 bot/h` de `500 mL`), `Tanques vinagre 30 d` (`no, 50–1,200 m³`).
- **Plataforma industrial de hojas (`5`):** `Extractora hojas` (`no, 2–20 t/h`), `Bodega etanol` (`no, 2–12×10 m³`), `Destilación` (`no, 25–200 L/h`), `Módulo Cítrico` (`no, 200–5,000 t/a`), `Módulo Xantana` (`no, 50–2,000 t/a`), `Módulo RO Hub` (`no, 2,000–50,000 t jugo/a` → concentrado `20 °Brix`).
- **Energía ZNI (`4`):** `Digestor CSTR` (`no, 500–4,000 m³`), `Motor biogás CHP` (`no, 50–400 kWe`), `Caldera de biomasa` (`no, 100–500 kWt`), `Red Pinch I5b` + `Bomba de calor` (`no, 25–200 kWt`).
- **Auxiliares fijos (`3`):** Cuarto frío `10 m³`, generador PSA $\text{N}_2$, dosificador DAP.

---

## 3. Ecuaciones Clave de Balance y Barrera de Inocuidad (`v16`)

1. **Balance de acidez 100% fruto (cero hojas, cero panela):**
   $$F_{\text{acid},q} = A_{\text{wine}}\, w_{v,q} + A_{\text{pj}}\, pj_{\text{food},q} + A_{\text{cj}}\, cj_{\text{food},q}, \qquad w_{v,q} + \frac{pj_{\text{food},q}}{1.06} + \frac{cj_{\text{food},q}}{1.05} \le \frac{F_{\text{acid},q}}{50.0}$$
2. **Reparto comercial del vinagre 100% piña:**
   $$v_{\text{bulk},q} + v_{\text{bot},q} = \frac{F_{\text{acid},q}}{50.0}$$
3. **Balance de jugos de hojas (exclusivamente no alimentario):**
   $$h_{je,q} + h_{jc,q} + h_{jx,q} + h_{jro,q} + h_{jd,q} + h_{jr,q} = 0.76\, h_{x,q}$$
4. **Flujo unidireccional de excedentes no alimentarios a la plataforma industrial:**
   $$pj_{\text{food},q} + pj_{\text{cit},q} + pj_{\text{xan},q} + pj_{\text{ro},q} \le \eta_{\text{pj}}\, P_{\text{cascara},q}, \qquad cj_{\text{food},q} + cj_{\text{cit},q} + cj_{\text{xan},q} + cj_{\text{ro},q} \le 0.60\, P_{\text{corazon},q}$$
   $$S_{\text{cit},q} = 0.0449\, h_{jc,q} + 0.104\, pj_{\text{cit},q} + 0.115\, cj_{\text{cit},q}, \qquad F_{\text{cit},q} = Y_{\text{cit}}\, S_{\text{cit},q}$$
   $$S_{\text{xan},q} = 0.0449\, h_{jx,q} + 0.104\, pj_{\text{xan},q} + 0.115\, cj_{\text{xan},q}, \qquad F_{\text{xan},q} = Y_{\text{xan}}\, S_{\text{xan},q}$$
   $$S_{\text{ro},q} = 0.0449\, h_{jro,q} + 0.104\, pj_{\text{ro},q} + 0.115\, cj_{\text{ro},q}, \qquad F_{\text{conc20},q} = \frac{S_{\text{ro},q}}{0.20}$$
5. **Harina de fibra dietaria (cáscara + corazón + lías/retenido):**
   $$F_{\text{harina}} = \eta_{\text{har,casc}} \sum_q \text{sec}_{\text{casc},q} + \eta_{\text{har,cor}} \sum_q \text{sec}_{\text{cor},q} + 0.11 \sum_q (\text{ldry}_q + \text{rdry}_q)$$
6. **Cierre exacto de capital y objetivo MILP↔TEA (`0.0000%`):**
   $$\text{FCI} = 3.1395 \left(\text{PEC}_{\text{aux}} + \sum_{u,k} c_{u,k}\, y_{u,k}\right), \qquad \max Z = \frac{1}{10^6}\left(\text{Rev}_{\text{tot}} - \text{Var}_{\text{tot}} - \text{Flete}_{\text{tot}} - A_F\,\text{PEC} - C_{\text{fix}}\right)$$
