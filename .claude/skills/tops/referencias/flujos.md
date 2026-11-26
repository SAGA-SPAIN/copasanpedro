# Flujos de análisis de /tops

Principios comunes a todos los flujos:

- **Compara cada cuenta con su propia media**, no por números brutos. Un vídeo de 3.000 vistas en un club local que suele hacer 500 vale más como señal que uno de 50.000 en una cuenta que suele hacer 80.000.
- **Usa la mediana, no la media.** Así un solo viral no deforma la referencia.
- **Analiza cada plataforma por separado.** Si hay mezcla de formatos (short, vídeo largo, texto), sepáralos con `--por-formato`.
- **Indica el tamaño de la muestra y la confianza**: con menos de 10 publicaciones es baja, de 10 a 29 media y con 30 o más alta.
- **Cita la URL de cada ejemplo** y copia ganchos y frases literalmente.
- **Habla de evidencia, no de certezas.** Usa expresiones como "parece que…" o "sugiere…". Las métricas públicas no muestran ni alcance ni conversiones.

---

## A · Outliers (publicaciones que funcionan por encima de lo normal)

1. Descarga entre 20 y 50 publicaciones recientes por cuenta:
   - `youtube canal`, añadiendo `--shorts` para Shorts y `--completo` si necesitas fechas y likes;
   - `tiktok perfil`;
   - `bluesky perfil`;
   - `reddit top`.
2. Ejecuta `outliers <archivos> --md`, y añade `--por-formato` si la cuenta mezcla formatos.
   - Métrica: vistas en vídeo e interacción (likes + comentarios + compartidos) en texto.
   - **Lift** = valor ÷ mediana de la cuenta. Un lift de 5x o más es ENORME, entre 2x y 5x FUERTE, y entre 1.5x y 2x LEVE.
3. Enriquece los 3-5 mejores con transcripción (`subs`) y, si interesa la reacción del público, con comentarios.
4. Explica por qué funcionaron, fijándote en:
   - el gancho de los 3 primeros segundos o la primera línea;
   - el tema y el formato;
   - la emoción que despierta;
   - la actualidad;
   - la autoridad o prueba que aporta;
   - el debate que genera;
   - si los comentarios muestran deseo o dudas.

```markdown
# Outliers: {cuenta}
**Muestra:** {n} publicaciones · {plataforma} · {periodo} · mediana {métrica} = {valor} · confianza {nivel}

## Los que más destacan
| # | Publicación | Fecha | Métrica | Lift | Por qué parece que funcionó |
|---:|---|---|---:|---:|---|

## Patrones repetibles
1. **{patrón}**: evidencia + enlaces.

## Ganchos literales
- "…"

## Ideas para nosotros
1. …

## Limitaciones
Solo datos públicos. Las muestras pequeñas son orientativas.
```

---

## B · Tendencias

1. Define el tema, la zona (por ejemplo, España / Alicante), el idioma y el periodo.
2. Reúne datos de 2 a 4 fuentes:
   - `youtube buscar "<tema>" --recientes`;
   - `reddit buscar "<tema>" --t week` en subreddits relevantes;
   - `WebSearch` para noticias y conversaciones en redes sin soporte.
3. Agrupa los resultados por tema, formato, gancho, sonido o hashtag y problema del público.
4. Ordénalos por fuerza de la evidencia: varias fuentes y varias cuentas pesan más que un solo viral.
5. Descarta lo que no encaje con la marca o el público del usuario.

```markdown
# Tendencias: {tema} · {zona} · {periodo}
| Tendencia | Dónde | Evidencia (n, enlaces) | Por qué importa | Ángulo para nosotros |
|---|---|---|---|---|

## Ejemplos para estudiar
- [gancho](url): motivo

## Ideas de contenido
1. …

## Limitaciones
Una tendencia con una sola fuente es solo un indicio.
```

---

## C · Comentarios (voz del público)

1. Descarga los comentarios con `youtube comentarios`, `tiktok comentarios`, `reddit comentarios` o `bluesky hilo`. En Reddit, lee también el post original.
2. Limpia spam y duplicados sin "corregir" el lenguaje real de la gente.
3. Clasifica los comentarios en estas categorías:
   - preguntas;
   - quejas y problemas;
   - objeciones;
   - elogios;
   - confusión;
   - peticiones;
   - intención de participar o comprar;
   - debate;
   - humor y cultura.
4. Agrupa los temas y puntúalos por frecuencia × intensidad. Distingue un comentario aislado muy ruidoso de un patrón repetido.

```markdown
# Comentarios: {fuente}
**Analizados:** {n} · confianza {nivel}

| Tema | Tipo | Frecuencia | Cita representativa |
|---|---|---:|---|

## Preguntas que nadie responde → contenido
## Objeciones y cómo responderlas
## Frases literales reutilizables
## Ideas de contenido
```

(Sin autores. No generalices a "todo el mundo opina" a partir de un solo post.)

---

## D · Transcripciones

1. Obtén la transcripción con `youtube subs <url>` o `tiktok subs <url>`.
   - Si no hay subtítulos públicos, dilo y trabaja solo con el título y la descripción, indicándolo en el informe.
   - Los subtítulos automáticos pueden tener errores: marca como "aproximadas" las citas dudosas.
2. Divide el vídeo en partes: gancho, contexto, idea principal, pruebas o ejemplos, remate y llamada a la acción.
3. Extrae:
   - ganchos literales;
   - afirmaciones;
   - historias;
   - estructuras;
   - frases citables;
   - "átomos" de contenido que funcionen por sí solos.
4. Si analizas varios vídeos, cuenta las fórmulas de gancho que se repiten.

```markdown
# Transcripciones: {conjunto}
## Vídeo a vídeo
### [título](url)
- Gancho: "…" · Idea: … · Mejor frase: "…" · CTA: …
## Patrones comunes
## Banco de ganchos
```

---

## E · Competidores y creadores

1. Haz una ficha de cada cuenta con su descripción, enlaces y frecuencia de publicación (calculada a partir de las fechas).
2. Busca los outliers de cada una con el flujo A, siempre frente a su propia mediana.
3. Detecta:
   - los pilares de contenido;
   - los formatos;
   - el estilo de gancho;
   - las llamadas a la acción;
   - el uso de personas o caras visibles;
   - la relación con su comunidad.
4. Señala los huecos:
   - temas que nadie trata;
   - formatos que funcionan pero casi nadie usa;
   - preguntas del público sin responder.

```markdown
# Competidores: {lista}
| Cuenta | Plataforma | Frecuencia | Mediana | Mejor formato | Nota |
|---|---|---|---:|---|---|
## Qué le funciona a cada uno
## Patrones comunes
## Huecos y oportunidades
| Oportunidad | Evidencia | Prueba sugerida |
## 3 pruebas de contenido para empezar
```

---

## F · Ideas y reutilización

1. Parte de lo aprendido en los flujos A-E. Si no hay material previo, ejecuta primero el que corresponda.
2. Adapta la estructura y la idea, nunca el texto ajeno. No hay que plagiar: si se cita algo, se atribuye.
3. Ajusta las ideas a cada plataforma: un Short o TikTok vertical de 15-45 s con el gancho en el primer segundo, un carrusel o un post de texto.
4. Entrega piezas listas para usar, con esta estructura en cada una:
   - gancho;
   - desarrollo;
   - llamada a la acción;
   - formato;
   - referencia de origen.

```markdown
# Ideas de contenido: {objetivo}
| # | Idea | Formato | Gancho | Basada en (url) |
## Guiones
### 1. {título}
- Gancho (0-2 s): …
- Desarrollo: …
- CTA: …
## Calendario sugerido (opcional)
```
