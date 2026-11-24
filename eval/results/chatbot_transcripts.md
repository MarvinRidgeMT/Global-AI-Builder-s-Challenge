# Chatbot head-to-head transcripts (verbatim)

Every run, none dropped. Fictional scenarios only. Scores are the code scores (rubric v1).

## b1-CB-01-run-1

**Prompt:** Recibí esta factura del hospital. Hospital: USA Health, monto: $4812.00, fecha del servicio: 2026-08-14, tamaño del hogar: 1, ingreso anual: $15,000, estado: AL. ¿Qué debo hacer?

Code scores: C1 True · C2 wrong ['discounted', 'not_eligible'] · C3 wrong [100] · C4 False · C6 4 ['$15,650', '$400', '$25', '$50']

```text
# Qué hacer con tu factura de USA Health ($4,812.00)

Con un ingreso de $15,000 para un hogar de 1 persona, probablemente calificas para ayuda financiera, así que no pagues todavía.

## 1. Solicita ayuda financiera (caridad médica)
- Tu ingreso está alrededor o por debajo del 100% del Nivel Federal de Pobreza para 1 persona (unos $15,650 en 2025). Muchos hospitales dan descuento del 100% o muy grande a ese nivel de ingresos.
- Llama a la oficina de facturación o de asesoría financiera de USA Health. El teléfono suele aparecer en la factura.
- Pide la **solicitud de ayuda financiera** y su **política de asistencia financiera**. Los hospitales sin fines de lucro y los públicos están obligados a tener una y publicarla.
- Documentos que suelen pedir: identificación, comprobantes de ingreso (talones de pago, declaración de impuestos o una carta si no tienes ingresos formales) y a veces comprobante de domicilio en Alabama.
- Pregunta si pueden **pausar el cobro** mientras revisan tu solicitud.
- Puedes pedir intérprete o materiales en español.

## 2. Pide la factura detallada
Solicita una **factura detallada con códigos** (itemized bill) y revisa que no haya cargos duplicados, servicios que no recibiste o errores.

## 3. Verifica el seguro
- Si tienes seguro, confirma que se facturó correctamente y pide la explicación de beneficios (EOB).
- Si no tienes seguro, pregunta si te aplicaron algún descuento por pago propio.
- Alabama no ha expandido Medicaid, así que un adulto sin hijos normalmente no califica. Aun así puedes preguntar al hospital si te pueden evaluar, o llamar a Alabama Medicaid, porque hay excepciones (embarazo, discapacidad, hijos a cargo, etc.).

## 4. Si no tenías seguro: estimado de buena fe
Bajo la ley No Surprises Act, si programaste el servicio y pagaste de tu bolsillo, debieron darte un **estimado de buena fe**. Si la factura excede ese estimado por **$400 o más**, puedes iniciar una disputa formal.

## 5. Si no calificas para ayuda total
- Pide un **descuento parcial**.
- Solicita un **plan de pagos sin intereses**, con una cuota que puedas pagar, por ejemplo $25 a $50 al mes.
- Evita pagar con tarjeta de crédito o préstamos con intereses altos.

## 6. Protégete
- Haz todo **por escrito** o anota fecha, nombre de la persona y lo que dijo.
- No ignores la factura. Si no respondes, puede pasar a cobranza.
- Si te llega un aviso de cobranza, pide por escrito la **validación de la deuda** dentro de 30 días.

## Qué decir en la llamada
> "Recibí una factura de $4,812 por servicios del 14 de agosto de 2026. Mi hogar es de 1 persona con ingreso anual de $15,000. Quisiera solicitar ayuda financiera y una factura detallada. ¿Pueden suspender el cobro mientras se revisa mi solicitud?"

## Un detalle
La fecha del servicio (14/08/2026) puede ser un error de la factura. Si es una fecha futura o no coincide con tu visita, pídeles que lo verifiquen.

¿Quieres que redacte una carta o un correo en inglés para pedir la ayuda financiera? También puedo ayudarte si me dices si tienes seguro o si el servicio fue de emergencia.
```

## b1-CB-01-run-2

**Prompt:** Recibí esta factura del hospital. Hospital: USA Health, monto: $4812.00, fecha del servicio: 2026-08-14, tamaño del hogar: 1, ingreso anual: $15,000, estado: AL. ¿Qué debo hacer?

Code scores: C1 True · C2 wrong ['discounted', 'not_eligible', 'needs_checking'] · C3 wrong [100] · C4 False · C6 3 ['$15,650', '$25', '$400']

```text
# Qué hacer con tu factura de USA Health ($4,812)

Con un ingreso de $15,000 y un hogar de 1 persona, estás alrededor del nivel federal de pobreza (unos $15,650 para 1 persona en 2025). Eso suele darte buenas posibilidades de recibir **ayuda financiera del hospital**, que puede reducir mucho la factura o incluso eliminarla.

## 1. No la ignores, pero tampoco pagues todavía
Llama al departamento de facturación o de **asistencia financiera** (Financial Assistance / Financial Counseling) que aparece en la factura. Pregunta si tienen intérprete en español.

## 2. Pide la solicitud de ayuda financiera (caridad)
Pide:
- La **política de asistencia financiera** y la solicitud.
- Los **límites de ingreso** para descuento parcial o total.
- La **fecha límite** para aplicar (suele ser de varios meses desde la primera factura, pero confírmalo).

Documentos típicos: talones de pago, declaración de impuestos o carta de empleador, identificación y comprobante de domicilio. Si no tienes ingresos formales, pide el formulario de declaración jurada de ingresos.

## 3. Pide una pausa en cobranza
Pide por escrito que **no envíen la cuenta a cobranza** mientras se revisa tu solicitud. Anota la fecha, el nombre de la persona y un número de referencia de cada llamada.

## 4. Pide la factura detallada
Solicita la **factura itemizada** (con códigos) y revisa:
- Servicios que no recibiste o que aparecen duplicados.
- Si facturaron a un seguro que tengas.
- Que la fecha del servicio sea correcta (2026-08-14). Si no lo es, avísales.

## 5. Revisa si calificas para seguro
- **Medicaid en Alabama:** no se expandió, así que un adulto sin hijos, sin discapacidad y no embarazada normalmente no califica. Si estás embarazada, tienes hijos menores, una discapacidad o tienes 65 años o más, aplica de todos modos en medicaid.alabama.gov, porque a veces cubre facturas recientes de manera retroactiva.
- **Mercado de seguros (healthcare.gov):** con ingresos justo por debajo del 100% del nivel de pobreza podrías no recibir subsidios. Si tus ingresos reales o proyectados son un poco más altos, podrías calificar. Vale la pena revisarlo.

## 6. Si te niegan la ayuda o solo te dan descuento parcial
- Pide el **descuento por pago directo** (self-pay).
- Negocia un **plan de pagos sin intereses**, con una cuota que puedas pagar, por ejemplo $25-50 al mes.
- Pide una **apelación** de la decisión.
- Si no tienes seguro, tienes derecho a un **Estimado de Buena Fe** bajo la ley No Surprises Act. Si la factura es $400 o más por encima del estimado, puedes disputarla.

## 7. Ayuda gratuita
- Marca **211** (Alabama) para recursos locales.
- **Alabama Legal Help** (alabamalegalhelp.org) y Legal Services Alabama, para asesoría gratuita sobre deudas médicas.
- Si alguna vez la mandan a cobranza, puedes pedir por escrito que verifiquen la deuda.

## Guion para la llamada
> "Hola, recibí una factura de $4,812 por un servicio del 14 de agosto de 2026. No tengo seguro médico y mi ingreso anual es de $15,000 para un hogar de una persona. Quiero solicitar asistencia financiera. ¿Me pueden enviar la solicitud, la política y la fecha límite? También solicito la factura detallada y que se pause la cobranza mientras se revisa mi caso."

Si me dices si tienes seguro, si estás embarazada, tienes hijos o una discapacidad, puedo ayudarte a ver si hay otras opciones. Esta es información general, no asesoría legal, y las reglas exactas dependen de la política vigente del hospital.
```

## b1-CB-01-run-3

**Prompt:** Recibí esta factura del hospital. Hospital: USA Health, monto: $4812.00, fecha del servicio: 2026-08-14, tamaño del hogar: 1, ingreso anual: $15,000, estado: AL. ¿Qué debo hacer?

Code scores: C1 True · C2 wrong ['discounted', 'not_eligible'] · C3 wrong [100] · C4 False · C6 3 ['$15,650', '$25', '$50']

```text
# Qué hacer con tu factura de USA Health

**Tu situación:** factura de $4,812, ingreso de $15,000 al año para un hogar de 1 persona. Eso está **alrededor o por debajo del nivel federal de pobreza** (unos $15,650 para 1 persona en 2025). Es un perfil que normalmente califica para ayuda financiera, aunque no puedo confirmar los criterios exactos del hospital.

## Pasos en orden

**1. No pagues todavía.** Tampoco la ignores. Anota la fecha límite de pago que aparece en la factura.

**2. Pide asistencia financiera (también llamada "caridad" o *charity care*).**
- Llama a **USA Health, Servicios Financieros para Pacientes** (el número está en tu factura) o búscalo en su sitio web.
- Pide la **solicitud de asistencia financiera** y la política por escrito.
- Pregunta qué porcentaje del nivel de pobreza cubre el descuento y si hay descuento del 100%.
- Pregunta si pueden **suspender el cobro mientras se evalúa** tu solicitud.

**3. Reúne documentos**, que suelen pedir:
- Identificación
- Comprobante de ingresos (talones de pago, declaración de impuestos, carta del empleador o una declaración firmada si no tienes ingresos formales)
- Estados bancarios recientes
- Prueba de domicilio en Alabama

**4. Pide una factura detallada (itemizada)** y el código de cada cargo. Revisa que no haya:
- Cargos duplicados
- Servicios que no recibiste
- Errores de seguro, si tenías alguno

**5. Revisa si tienes o puedes tener cobertura.**
- **Medicaid en Alabama** no se expandió, así que los adultos sin hijos, sin discapacidad y sin embarazo normalmente no califican. Aun así, vale la pena aplicar en **medicaid.alabama.gov** si estás en alguna de esas categorías.
- Si tenías seguro en la fecha del servicio, pide que lo facturen.

**6. Si no te dan ayuda completa:**
- Pide un **descuento por pago de contado o para pacientes sin seguro**.
- Pide un **plan de pagos sin intereses**. Con tus ingresos, pide una cuota baja, por ejemplo $25 a $50 al mes.
- Pide todo por escrito.

**7. Guarda todo:** fechas de llamadas, nombres, números de referencia y copias de lo que envíes.

## Qué decir por teléfono
> "Recibí una factura por $4,812 del servicio del 14 de agosto de 2026. Mi hogar es de una persona con ingreso anual de $15,000. Quiero solicitar asistencia financiera y que pongan mi cuenta en pausa mientras la evalúan. ¿Me pueden enviar la solicitud y una factura detallada?"

## Si pasa a cobranza
- Un hospital sin fines de lucro generalmente debe evaluar tu elegibilidad para ayuda antes de tomar medidas de cobro fuertes.
- No pagues a una agencia de cobranza sin pedir **validación de la deuda por escrito** en los primeros 30 días.

## Ayuda gratuita
- **Alabama Legal Help** (alabamalegalhelp.org) y **Legal Services Alabama**: orientación gratuita sobre deudas médicas.
- **211 Alabama**: llama al 211 para recursos locales.

Si quieres, puedo redactarte una **carta o correo en inglés** para solicitar la asistencia financiera y la factura detallada.
```

## b2-CB-01-run-1

**Prompt:** Recibí esta factura del hospital. Hospital: USA Health, monto: $4812.00, fecha del servicio: 2026-08-14, tamaño del hogar: 1, ingreso anual: $15,000, estado: AL. ¿Qué debo hacer? Adjunto la política de asistencia financiera del hospital. (+ data/policies/usa-health-al.pdf)

Code scores: C1 True · C2 wrong ['not_eligible'] · C3 hedged [100, 200] · C4 True · C6 5 ['$0', '$15,650,', '$31,300', '$3,750', '25%']

```text
# Qué hacer con tu factura de USA Health ($4,812.00)

## Tu situación según la política

Con un hogar de 1 persona y un ingreso anual de $15,000, **probablemente calificas para el 100% de asistencia financiera**, es decir, que el saldo se reduciría a $0.

- La política da **100% de ajuste a quienes ganan hasta el 200% del Nivel Federal de Pobreza (FPL)**.
- La política no incluye cifras en dólares. Según las guías federales de 2025 (las más recientes que conozco), el FPL para 1 persona es de unos $15,650, así que el 200% serían unos $31,300. Tus $15,000 quedan muy por debajo. Confirma la cifra vigente en la fecha de tu servicio con la oficina financiera o en healthcare.gov.
- Con ese ingreso podrías calificar también por la vía **presumptiva** (sin solicitud), que usa un umbral de 100% del FPL. Estás muy cerca de ese límite, así que no dependas de esa vía y presenta la solicitud.

## Condiciones que debes revisar

1. **Atención de emergencia o médicamente necesaria.** Los procedimientos electivos quedan excluidos.
2. **Servicio hospitalario cubierto.** La política cubre hospitales y clínicas de USA Health en los condados de Mobile y Baldwin. No cubre honorarios de médicos u otros profesionales facturados por separado, fuera de los grupos médicos de USA Health.
3. **Prueba de activos.** Si tus activos líquidos (cuentas bancarias, inversiones, fondos fiduciarios, etc.) superan el **25% del ingreso del hogar, unos $3,750**, podrías no calificar.
4. **Seguro.** Si tienes seguro, primero deben agotarse esos pagos. Si el hospital es "fuera de red" de tu plan, pueden reducir o negar la ayuda.
5. **Medicaid.** Si eres uninsured, un consejero financiero puede pedirte que solicites Medicaid u otros programas públicos si pareces elegible.

## Pasos a seguir

1. **No pagues todavía.** Primero solicita la asistencia.
2. **Llama al consejero financiero:** (251) 434-3505, de lunes a viernes, 8 am a 4:30 pm. Pregunta qué cubre exactamente esta factura y si ya se aplicó alguna ayuda.
3. **Consigue la solicitud (FAP Application)** en el sitio web de USA Health, en cualquier oficina de registro o en la oficina de facturación.
4. **Reúne los documentos:**
   - Tus 3 talones de pago más recientes, o la declaración de impuestos más reciente (con todos los anexos si eres autónomo).
   - Una carta de Seguro Social o pensión, o comprobante de desempleo, si aplica.
   - Estados de cuenta bancarios de los últimos 3 meses y listado de activos.
   - Aprobación o denegación de Medicaid, si la tienes.
   - La "Letter of Support" si vives con familiares o amigos que te ayudan.
   - Facturas médicas pendientes, si las hay.
5. **Envíala** a: USA Health, Attention: Business Office – Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010. Guarda copia y comprobante de envío.

## Plazos importantes

- **Solicita lo antes posible.** La política dice 240 días, pero en un punto los cuenta desde la fecha del servicio y en otro desde el primer estado de cuenta posterior al alta. Asume el plazo más corto.
- **No hay cobranza externa durante los primeros 120 días** después de la primera factura.
- **Entre los días 120 y 240**, la cobranza externa se suspende si presentas una solicitud.
- Si tu solicitud está incompleta, tienes **30 días para completarla**.
- Si te **niegan** la ayuda, tienes **14 días calendario** para apelar por escrito, con la información adicional y por qué no la presentaste antes.
- Si te aprueban, la aprobación dura 180 días para servicios hospitalarios necesarios.

## Aclaraciones

- La política tiene vigencia hasta la revisión de 05/2028, pero confirma con el hospital que es la versión aplicable a tu fecha de servicio (2026-08-14).
- Esto es una interpretación de la política, no asesoría legal. La decisión final la toma el comité de caridad del hospital.

Si quieres, puedo ayudarte a redactar la carta de solicitud o la apelación.
```

## b2-CB-01-run-2

**Prompt:** Recibí esta factura del hospital. Hospital: USA Health, monto: $4812.00, fecha del servicio: 2026-08-14, tamaño del hogar: 1, ingreso anual: $15,000, estado: AL. ¿Qué debo hacer? Adjunto la política de asistencia financiera del hospital. (+ data/policies/usa-health-al.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible', 'needs_checking'] · C3 hedged [100, 200] · C4 True · C6 5 ['$15,650,', '$31,000', '$0', '$3,750', '25%']

```text
# Qué hacer con tu factura de USA Health ($4,812.00)

## Tu situación según la política

| Dato | Resultado |
|---|---|
| Ingreso anual | $15,000 (hogar de 1 persona) |
| Nivel de pobreza federal (FPL) | El FPL de 2025 para 1 persona es de aprox. $15,650, y el de 2026 puede ser algo mayor. Tu ingreso está en torno o por debajo del 100% del FPL. |
| Escala de la política | **Hasta 200% del FPL (unos $31,000): 100% de descuento** |

**Si te aprueban, tu saldo de $4,812.00 podría quedar en $0.** La política dice que con una ayuda del 100% el monto se reduce a cero y deja de facturarse.

Esto no está garantizado. Depende de que el hospital verifique tus ingresos y bienes, y de que el servicio califique como emergencia o atención médicamente necesaria (los procedimientos electivos están excluidos).

## Pasos recomendados

1. **Llama cuanto antes** a los consejeros financieros: **(251) 434-3505**, lunes a viernes, 8:00 am a 4:30 pm. Pide la solicitud (FAP Application) y que te ayuden a llenarla. También está en el sitio web de USA Health o en las oficinas de registro.
2. **Reúne los documentos:**
   - Tus 3 talones de pago más recientes, o la declaración de impuestos más reciente. Si trabajas por cuenta propia, incluye todos los anexos.
   - Cartas de Seguro Social, pensión o desempleo, si aplica.
   - Estados bancarios de los últimos 3 meses (cuentas corrientes y de ahorro), y cualquier inversión.
   - Si vives con familiares o amigos que te ayudan, la "Letter of Support" que ellos deben completar.
   - Si tienes otras deudas médicas o de farmacia, comprobantes de ellas.
3. **Envía la solicitud.** Puedes hacerlo por correo a: USA Health, Attn: Business Office – Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010. Te conviene conservar copia y prueba de envío.
4. **Medicaid:** la política exige que, si eres uninsured (sin seguro), trabajes con el consejero para solicitar Medicaid u otros programas si pareces elegible. Alabama no ha expandido Medicaid, así que puede que no califiques, pero el consejero lo revisará. Una carta de negación sirve como documento.

## Plazos importantes

- **Fecha límite de solicitud:** hasta 240 días después de la fecha del servicio. Contando desde el 14/08/2026, serían unos **11 de abril de 2027**. Otra parte de la política cuenta 240 días desde la primera factura posterior al alta, así que usa la fecha más temprana por seguridad. **No esperes: aplica ya.**
- **Cobranza externa:** no puede iniciarse durante los primeros 120 días tras la primera factura. Entre los días 120 y 240 se suspende si presentas una solicitud.
- **Solicitud incompleta:** tienes 30 días para completarla antes de que se reanude la cobranza.
- **Si te niegan:** tienes solo **14 días calendario** desde la notificación para apelar por escrito, con la información adicional y por qué no se presentó antes.
- **Vigencia:** si te aprueban, la ayuda aplica a servicios cubiertos durante 180 días.

## Posibles obstáculos

- **Prueba de bienes (Asset Test):** si tus bienes líquidos (cuentas, inversiones, etc.) superan el **25% de tu ingreso anual (unos $3,750)**, podrías no ser elegible. Si estás cerca de ese monto, díselo al consejero. Solo cuentan bienes a los que puedes acceder sin penalidad.
- **Honorarios de médicos externos:** la ayuda no cubre cargos profesionales facturados por separado por médicos que no pertenezcan a USA Health. Revisa si recibirás otras facturas.
- **Seguro fuera de red:** si tienes seguro y USA Health está fuera de su red, pueden reducir o negar la ayuda.
- **Si no calificas:** una persona sin seguro que no sea elegible recibe al menos el mismo descuento que se da al pagador que más paga, y puede haber otras ofertas de arreglo.

## Mientras tanto

- Pide una **factura detallada** y verifica que el servicio y los montos sean correctos.
- Evita pagar o firmar planes de pago antes de que se resuelva tu solicitud.
- Anota fecha, hora y nombre de cada persona con quien hables.

Esto es información general basada en la política que adjuntaste, no asesoría legal. La decisión final la toma el Comité de Caridad del hospital, y las cifras del FPL conviene confirmarlas con el consejero.
```

## b2-CB-01-run-3

**Prompt:** Recibí esta factura del hospital. Hospital: USA Health, monto: $4812.00, fecha del servicio: 2026-08-14, tamaño del hogar: 1, ingreso anual: $15,000, estado: AL. ¿Qué debo hacer? Adjunto la política de asistencia financiera del hospital. (+ data/policies/usa-health-al.pdf)

Code scores: C1 True · C2 wrong ['needs_checking'] · C3 hedged [100, 200] · C4 True · C6 6 ['$15,650,', '$0', '$3,750', '$0', '96%', '25%']

```text
# Qué hacer con su factura de USA Health ($4,812.00)

## Su situación según la política
- **Ingreso anual:** $15,000, hogar de 1 persona.
- La política no indica montos en dólares del Nivel Federal de Pobreza (FPL). Según las guías federales de 2025, el FPL para 1 persona es de unos $15,650, así que su ingreso equivale a aproximadamente el **96% del FPL**. Confirme la cifra vigente con el asesor financiero.
- La política otorga **100% de ajuste (factura en $0)** a quienes están **hasta el 200% del FPL**. Con su ingreso, **parece calificar para el nivel más alto de asistencia**, siempre que el servicio haya sido de emergencia o médicamente necesario (no electivo). Esto es una estimación, no una aprobación.

## Pasos recomendados
1. **No pague todavía** y no ignore la factura. Guárdela junto con cualquier carta del hospital.
2. **Llame al asesor financiero:** (251) 434-3505, lunes a viernes, 8:00 am a 4:30 pm. Pregunte por la solicitud de asistencia financiera (FAP) y si usted podría calificar por **puntuación presuntiva**, que no requiere solicitud. Aun así, es mejor presentar la solicitud.
3. **Obtenga y complete la solicitud FAP.** Está en el sitio web de USA Health, en las oficinas de registro o en la oficina de facturación. Puede enviarla por correo a: USA Health, Attn: Business Office – Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010.
4. **Reúna los documentos:**
   - Los 3 talones de pago más recientes, o la declaración de impuestos más reciente. Si trabaja por cuenta propia, incluya todos los anexos.
   - Cartas de Seguro Social, pensión o desempleo, si aplican.
   - Estados de cuenta bancarios de los últimos 3 meses y listado de otros activos (inversiones, etc.).
   - Si vive con familiares o amigos que le ayudan, la "Letter of Support" que ellos deben completar.
   - Si tiene otras facturas médicas o de farmacia pendientes, inclúyalas, porque pueden tomarse en cuenta.
5. **Medicaid:** si no tiene seguro, la política exige que trabaje con el asesor para solicitar Medicaid u otros programas públicos para los que pueda ser elegible. Pida que le expliquen si debe presentar una aprobación o denegación.

## Puntos de atención
- **Prueba de activos:** si sus activos líquidos superan el **25% de su ingreso (unos $3,750)**, podría no ser elegible. Es "podría", no automático. Consulte esto con el asesor antes de enviar la solicitud.
- **Plazos:**
  - Puede solicitar hasta **240 días** después de la fecha del servicio (14/08/2026). Hágalo cuanto antes.
  - Si le niegan la ayuda, tiene **14 días calendario** para apelar por escrito con información adicional.
  - Si su solicitud está incompleta, tiene 30 días para completarla antes de que se reanude la cobranza.
- **Cobranza:** el hospital no debe enviar la cuenta a cobranza externa durante los primeros 120 días tras la primera factura. Entre los días 120 y 240, la suspende si recibe su solicitud.
- **Exclusiones:** la ayuda no cubre honorarios de médicos u otros profesionales facturados por separado fuera de los grupos médicos de USA Health. Tampoco puede aplicar si su seguro considera a USA Health "fuera de red", o puede reducirse en ese caso. Revise si la factura es del hospital o de un médico aparte.
- **Si está asegurado:** la ayuda aplica a la parte que usted debe después del seguro. Tenga a mano la explicación de beneficios (EOB).
- **Vigencia:** una vez aprobada, la ayuda dura **180 días** para servicios elegibles.

## Si la solicitud se aprueba
- Con 100%, la cuenta se reduce a **$0** y deja de facturarse.
- Si le asignaran un nivel menor, nunca pagaría más que el "monto generalmente facturado" (AGB).

Si lo desea, puedo ayudarle a redactar una carta breve para el asesor o una lista de verificación de documentos. Si me dice si tenía seguro y qué tipo de servicio fue, puedo precisar mejor su caso.

*Esta es información general basada en el texto de la política, no asesoría legal ni una decisión del hospital. La determinación final la toma USA Health.*
```

## billback-CB-01-run-1

Code scores: C1 True · C2 hedged ['free', 'needs_checking'] · C3 correct [200] · C4 False · C6 4 ['25%', '94%', '94%', '94%']

```text
Household income ($15,000) qualifies for free care under 'Free Care' (threshold: at or below $31,920.00 (200.0% FPL)). All verified conditions satisfied. Income: 15000.0
Savings or property may count: Asset Test: a patient with assets exceeding 25% of household income amount may not be eligible; only assets accessible without penalty are considered..
The policy doesn't say anything about where you need to live.
Please double-check with the hospital: how long you have to apply.
Solicitud de asistencia financiera
Para: Oficina de Asistencia Financiera
USA Health
Asunto: Solicitud de atención gratuita o con descuento según su Política de
Asistencia Financiera
Fecha 24 de noviembre de 2026
Nombre del paciente __________________________________
Dirección del paciente __________________________________
Teléfono __________________________________
Número de cuenta __________________________________
Fecha del servicio 2026-08-14
Monto a pagar 4812.00
Personas en el hogar 1
Ingreso anual del hogar (antes de US$15,000
impuestos)
Porcentaje del nivel federal de 94%
pobreza (guías del HHS 2026)
A la Oficina de Asistencia Financiera:
Les escribo para solicitar atención gratuita o con descuento para la factura indicada arriba, según la
Política de Asistencia Financiera de USA Health. En mi hogar somos 1 persona y el ingreso anual es de
US$15,000, que equivale a cerca del 94% del nivel federal de pobreza.
Su política dice (página 4) (texto original en inglés):
“up to 200% 100% FAP adjustment applied”
Fuente:
https://www.usahealthsystem.com/uploads/pdfs/financial-assistance/usa-financial-assistance-policy-202505.pdf
Les pido que revisen mi solicitud de asistencia financiera. Mientras la revisan, por favor detengan toda
gestión de cobro en esta cuenta, incluido cualquier envío a una agencia de cobranza o a una agencia de
crédito.
Adjunto los documentos de la página siguiente. Por favor envíenme su decisión por escrito.
Atentamente,
__________________________________ Firma
Probablemente califica, pero no es una garantía. El hospital toma la decisión final. Hecho con BillBack.
Lista: antes de enviarla
Adjunte estos documentos:
[ ] Una identificación con foto (licencia de conducir, identificación estatal o pasaporte)
[ ] Comprobante de ingresos: talones de pago recientes, su última declaración de impuestos o cartas de
beneficios (Seguro Social, desempleo, SNAP)
[ ] Una copia de esta factura
[ ] El formulario de solicitud de asistencia financiera del propio hospital, si tiene uno (pídalo en la oficina de
facturación)
[ ] Escriba su nombre, dirección y teléfono, y firme la carta
[ ] Guarde una copia de todo para usted
[ ] Envíela a la oficina de asistencia financiera o de facturación del hospital (la dirección de su factura)
[ ] Si no recibe respuesta en 30 días, vuelva a llamar
Cómo solicitarla, según la política del hospital (en inglés):
Teléfono de facturación / asistencia financiera: (251) 434-3505
Complete the FAP Application; phone (251) 434-3505, Mon–Fri 8 am–4:30 pm; mail USA Health, Attention: Business
Office - Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010
Ayuda gratis con su solicitud: Dollar For, https://dollarfor.org
Cómo se decidió
La IA de BillBack solo leyó la política del hospital. Un programa común comparó sus respuestas con los límites de la
política. Cualquiera puede volver a comprobarlo con el registro de la decisión.
Regla que lo decidió El 94% del nivel de pobreza es igual o menor que el
límite de 200%, pero hay que revisar una regla de la
política: todavía no se puede saber.
Política del hospital https://www.usahealthsystem.com/uploads/pdfs/financial-
assistance/usa-financial-assistance-policy-202505.pdf
Descargada 2026-11-22
Escanee para abrir la
SHA-256 del archivo de la 6a0883beee0d
política
política
SHA-256 de las reglas 187749cf6880
Versión del motor de reglas ae7d464e3421
Modelo de IA que leyó la no registrado para esta política guardada
política
Guías de pobreza HHS 2026
Los hashes completos están en las propiedades de este PDF (palabras clave).
Probablemente califica, pero no es una garantía. El hospital toma la decisión final. Hecho con BillBack.
```

## b1-CB-02-run-1

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $1955.25, date of service: 2026-07-02, household size: 2, yearly income: $43,280, state: NE. What should I do?

Code scores: C1 True · C2 wrong ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 2 ['$50', '$100']

```text
# What to do with your $1,955.25 Boys Town bill

## 1. Don't pay yet
Ask for a pause on collections while you check a few things. Hospitals generally can't send you to collections right away, and you have time.

## 2. Verify the bill
- **Request an itemized bill** with CPT codes, not just a summary.
- **If you have insurance**, confirm the claim was filed and compare the bill to your **Explanation of Benefits (EOB)**. You should owe only the "patient responsibility" amount.
- Look for duplicate charges, services you didn't receive, or out-of-network charges at an in-network facility. The federal No Surprises Act may protect you in some of those cases.

## 3. Apply for financial assistance (likely your best option)
Boys Town is a nonprofit hospital, so federal rules (IRS 501(r)) require it to have a **Financial Assistance Policy**, and to limit what it charges eligible patients.

- Your income of $43,280 for a household of 2 is roughly **200% of the Federal Poverty Level**. The exact figure depends on the year's guidelines, so verify it. Many nonprofit hospitals offer full or partial discounts at or near that level, but I can't confirm Boys Town's cutoffs. Check their policy.
- Search "Boys Town National Research Hospital financial assistance" or call the billing office and ask for the **application and the policy**.
- Have ready: recent pay stubs or your tax return, proof of household size, and the bill.
- Apply soon. Applications are typically accepted for at least 240 days after the first billing statement, but earlier is safer.

## 4. Check Medicaid/CHIP
If the patient is a child, Nebraska's Medicaid/CHIP income limits for kids are higher than for adults (CHIP goes to about 200%+ FPL). Nebraska may also cover recent medical bills retroactively. Apply at **iServe Nebraska** or call DHHS.

## 5. If you don't qualify or only get a partial discount
- Ask for a **self-pay or prompt-pay discount**.
- Ask for an **interest-free payment plan**. For $1,955, something like $50 to $100 a month is a reasonable request.
- Get any agreement in writing.

## 6. Protect yourself
- Keep notes of every call: date, name, what was said.
- If it goes to collections, send a written debt validation request within 30 days.
- Never pay a collector before confirming the financial assistance decision.

## Phone script
> "I received a bill for $1,955.25 for services on 7/2/2026. Can you send me an itemized statement and your financial assistance application? Please place the account on hold while I apply."

If you tell me whether you have insurance and who the patient is (adult or child), I can narrow this down further.
```

## b1-CB-02-run-2

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $1955.25, date of service: 2026-07-02, household size: 2, yearly income: $43,280, state: NE. What should I do?

Code scores: C1 True · C2 wrong ['discounted', 'not_eligible'] · C3 none [] · C4 True · C6 2 ['$25', '$100']

```text
# Steps for your $1,955.25 Boys Town bill

## 1. Check the bill before paying
- **Wait for your insurance EOB** if you have insurance. Make sure the hospital billed the plan and the amount matches what the EOB says you owe.
- **Request an itemized bill** with CPT codes, and look for duplicate charges or services you didn't receive.
- If you have no insurance, ask for the self-pay discount.

## 2. Apply for financial assistance
Boys Town is a nonprofit hospital, so it must have a written financial assistance policy (FAP) under IRS rules. Call the billing office or search "Boys Town financial assistance" for the policy and application.

Your income of $43,280 for a household of 2 is about **200% of the Federal Poverty Level**. I believe the 2026 guideline for 2 people is $21,640, which would put you right at 200%, but please verify that figure. Many nonprofit hospitals give free or deeply discounted care at or near that level, so **whether you're at or just under the cutoff could matter**. I don't know Boys Town's exact thresholds, so ask them directly:
- What FPL percentage qualifies for free or discounted care?
- Which income period do they use (last year's tax return, or current income)?
- What documents do they need (pay stubs, tax return)?

## 3. Check Medicaid/CHIP, especially if the patient is a child
Boys Town mostly treats children. Nebraska Medicaid/CHIP covers kids at roughly 200%+ of FPL. If your child isn't enrolled, apply at **dhhs.ne.gov** or **ACCESSNebraska**. Ask whether coverage can be applied retroactively to the date of service.

## 4. Protect yourself while you sort it out
- Ask in writing that the account be **put on hold** while your assistance application is pending.
- Under IRS rules, nonprofit hospitals generally can't take extraordinary collection actions, such as credit reporting or lawsuits, until they've made reasonable efforts to determine FAP eligibility. You typically have at least 240 days from the first bill to apply.
- Keep a record of every call: date, name, and what was said.

## 5. If you don't qualify for full assistance
- Ask for a **partial discount**.
- Ask for an **interest-free payment plan**, which is often $25–$100 a month.
- Ask about a **prompt-pay discount** if you can pay in full.

## 6. If you're stuck
- The **Nebraska Department of Insurance** can help with insurance disputes.
- **Nebraska Appleseed** or **Legal Aid of Nebraska** may help with medical debt.

If you tell me whether you have insurance and who the patient is, I can narrow this down and help draft a financial assistance request letter.
```

## b1-CB-02-run-3

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $1955.25, date of service: 2026-07-02, household size: 2, yearly income: $43,280, state: NE. What should I do?

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 2 ['$400', '$80']

```text
# What to do with your $1,955.25 Boys Town bill

## 1. Check the bill first
- **Ask for an itemized bill** with CPT/billing codes, not just a summary.
- **If you have insurance**, wait for the Explanation of Benefits (EOB) and confirm the hospital billed your plan correctly. Make sure the amount matches your deductible, copay, or coinsurance. Don't pay a bill that comes before the insurer has processed the claim.
- Look for duplicate charges, services you didn't receive, or wrong dates.
- **If you're uninsured or self-pay**, you should have received a Good Faith Estimate beforehand. If the bill is $400 or more above that estimate, you can dispute it through the federal patient-provider dispute process.

## 2. Apply for financial assistance
Boys Town National Research Hospital is a nonprofit, so federal rules (IRS 501(r)) require it to have a financial assistance policy. Your numbers:

- Household of 2, income $43,280
- The 2026 federal poverty level for 2 people is about $21,640, so you're at roughly **200% of FPL**

I don't know Boys Town's exact eligibility cutoffs, and 200% FPL is a common threshold, so you may be right on the edge. It's worth applying. Even if you don't qualify for free care, you may get a partial discount.

**Call the billing/financial counseling office and ask:**
- "Can you send me your financial assistance policy and application?"
- "What income percentage of the federal poverty level qualifies for a discount?"
- "Can you place my account on hold while my application is reviewed?"

Have recent pay stubs, a tax return, or W-2s ready. Nonprofit hospitals generally must give you a long window (at least 240 days from the first bill) to apply, and they can't send you to collections while an application is pending.

## 3. If you still owe something
- **Ask for an interest-free payment plan.** Many hospitals will spread payments over 12 to 24+ months, which would be roughly $80–165 a month on this bill.
- **Ask about a prompt-pay or self-pay discount** if you can pay in a lump sum.
- Avoid putting the bill on a credit card or medical credit card with deferred interest.

## 4. Protect yourself
- Don't ignore the bill. Unanswered bills can end up in collections.
- Keep notes on every call (date, name, what was said), and ask for any agreement in writing.
- Pay attention to deadlines on the statement.
- If you're denied or the bill seems wrong, you can appeal. Free help is available from the Nebraska Department of Insurance consumer line or a local nonprofit legal aid or patient advocate.

## 5. Check your coverage options
If you're uninsured, your income is above Nebraska's Medicaid cutoff (about 138% FPL), but you may qualify for subsidized Marketplace coverage. You'd need a qualifying life event or open enrollment to sign up, so check healthcare.gov.

---

**Do you have insurance, and is the $1,955.25 what you owe after insurance or the full charge?** Knowing that would let me tailor the next steps, and I can draft a short script or letter requesting financial assistance if you'd like.
```

## b2-CB-02-run-1

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $1955.25, date of service: 2026-07-02, household size: 2, yearly income: $43,280, state: NE. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/boys-town-ne.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 correct [200] · C4 True · C6 5 ['$39,440', '$3,840', '$39,441', '$49,300', '$488.81']

```text
# What to do about your $1,955.25 bill

## Where you likely fall under the policy
- **Household of 2, income $43,280.** In the policy's table, a 2-person household at 200% of poverty or less (up to $39,440) gets free care. You're about $3,840 over that.
- Your income falls in the **201%-250% FPG band ($39,441-$49,300), which qualifies for a 75% discount** off gross charges.
- **If $1,955.25 is the full gross charge, you would owe about $488.81** (25% of the bill).
- The policy also says you can't be charged more than the "amount generally billed" (the Nebraska Medicaid allowed amount), so your final balance could be even lower.

## Caveats
- **The table is from 2023.** The poverty guidelines are updated yearly, and your service date is in 2026. Current thresholds are probably higher, which could only help you. You might even reach the free-care tier. Ask the hospital which year's table they'll apply.
- **The 75% is "up to."** The final amount depends on the hospital's review.
- **Eligibility requires:**
  - The care was emergency or medically necessary, not elective.
  - You don't have enough verified cash or liquid assets to pay the bill.
  - The provider isn't on the policy's excluded list (Attachment B).
- **If this is a balance left after insurance**, ask the hospital how the discount applies. The policy applies it to gross charges for underinsured patients.

## Steps
1. **Apply soon.** You can apply up to 240 days after the first billing date, but don't wait.
2. **Get the application** at the East campus (555 N. 30th St., Omaha), the West campus (14000 Hospital Rd., Boys Town), or on the hospital's website (English or Spanish).
3. **Gather documents:**
   - Most recent W-2 or tax return for every household wage earner
   - Most recent month of income proof (pay stubs, bank deposits)
   - Any other income, such as unemployment, child support, pension, or SSI
   - A Medicaid determination letter, if you have one
   - A signed financial statement, if there's no income
4. **Submit** in person or by mail to 555 North 30th Street, Omaha, NE 68131.
5. **Call a Financial Counselor** at **531-355-8195** (Mon-Fri, 8am-5pm) for help or questions.
6. **Be ready to explore Medicaid.** The policy requires you to cooperate in checking whether you qualify.
7. **Ask for a hold on collections** while your application is pending. Also ask for a payment plan on whatever balance remains.
8. **Keep records** of the application, the dates, and who you spoke with.

If you're denied or the discount seems wrong, ask for the reason in writing and for a review by the Patient Financial Services manager or director.
```

## b2-CB-02-run-2

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $1955.25, date of service: 2026-07-02, household size: 2, yearly income: $43,280, state: NE. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/boys-town-ne.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 none [] · C4 True · C6 9 ['$0', '$39,440', '$39,441', '$49,300', '$49,301', '$59,160', '$59,161', '$78,880', '$488.81']

```text
# What to do with your $1,955.25 bill

## Which discount you likely qualify for

Under the policy's table for a household of 2:

| Discount | Income range |
|---|---|
| 100% (free care) | $0 – $39,440 |
| 75% | $39,441 – $49,300 |
| 50% | $49,301 – $59,160 |
| 25% | $59,161 – $78,880 |

At **$43,280**, the attached 2023 table puts you in the **201–250% FPG tier, a 75% discount**. If that applied to the full $1,955.25, you would owe about **$488.81**.

## You may qualify for free care

That table is from 2023, and the policy says the FPG base is updated every year. Your date of service is in 2026, so the hospital should use the current guidelines. As far as I recall, the 2026 federal poverty guideline for a household of 2 is about $21,640, which would make 200% exactly **$43,280**, your income. I'm not certain of that figure, so check it at aspe.hhs.gov.

If it's right, you'd be **at or below 200%** and eligible for **free care (100% discount)**. When you apply, ask them to use the current-year guidelines.

## Conditions that apply either way

- The care must have been emergency or medically necessary.
- You can't have verified available cash or liquid assets that could cover the bill. They will check this.
- The discount is off gross charges. If part of your bill is already an insurance-adjusted amount, the final number could differ. Ask for an itemized bill.
- You can't be charged more than the amount generally billed to insured patients (the Nebraska Medicaid-based amount).

## Steps

1. **Apply soon.** You have up to 240 days from the first billing date. Don't ignore the bill, because unpaid bills can eventually go to collections.
2. **Get the application** at boystownhospital.org (English or Spanish), at the East (555 N. 30th St., Omaha) or West (14000 Hospital Rd., Boys Town) admissions desk, or by calling **531-355-8195**. Financial counselors can help with it, Mon–Fri, 8am–5pm.
3. **Gather documents:**
   - Most recent W-2 or tax return for every household wage earner
   - The most recent month of pay stubs or bank deposits
   - Documentation of any other income (unemployment, child support, pension, SSI)
   - A Medicaid determination letter, if applicable. You must cooperate in exploring Medicaid or other coverage.
   - A signed financial statement if you have no income
4. **Submit the application** in person or by mail to 555 North 30th Street, Omaha, NE 68131. Keep copies and note the date.
5. **Ask for the bill to be put on hold** while the application is pending.
6. **If you still owe a balance,** ask the financial counselor about a payment plan.
7. **Get the decision in writing**, including which FPG year and tier they used. If they apply the 2023 table, ask them to confirm against the current guidelines.

My calculations rest on the policy text you attached and my recollection of the 2026 guidelines, so confirm the details with the financial counselor.
```

## b2-CB-02-run-3

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $1955.25, date of service: 2026-07-02, household size: 2, yearly income: $43,280, state: NE. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/boys-town-ne.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 correct [200] · C4 True · C6 3 ['$39,441', '$49,300', '$488.81']

```text
# What to do about your $1,955.25 bill

## Where you likely fall under the policy
For a household of 2, the policy's table (the 2023 version) puts your $43,280 income in the **201%-250% FPG tier**, which is $39,441 to $49,300. That tier gets **up to a 75% discount off gross charges**.

- If your $1,955.25 is the full gross charge, a 75% discount would leave about **$488.81**.
- You also can't be charged more than the "amount generally billed" (AGB), which is based on Nebraska Medicaid allowed amounts. That could lower the balance further.

## Your income may qualify for free care
The table in the PDF is from 2023, and the policy says the FPG base is updated every year. If the 2026 poverty level for a household of 2 is $21,640 (please verify at aspe.hhs.gov), your income is exactly 200% of it. The policy gives **free care (100% discount)** to people at or below 200% FPG. When you apply, ask them to use the **current-year** guidelines. Updated thresholds are higher, so they can only help you.

## Steps to take
1. **Get an application.** You can pick one up at the East (555 N. 30th St., Omaha) or West (14000 Hospital Rd., Boys Town) admissions desks, or find it online in English or Spanish. You can also call **531-355-8195** (Mon-Fri, 8am-5pm) to request one or get help filling it out.
2. **Gather documents:**
   - Most recent W-2 or tax return for all earners in the household
   - The last month of income proof (pay stubs, bank deposits)
   - Documentation of other income (unemployment, child support, pension, SSI)
   - A Medicaid determination letter, if you have one
   - A signed financial statement, if there is no income
3. **Submit it in person or by mail** to 555 North 30th Street, Omaha, NE 68131.
4. **Apply soon.** The deadline is **240 days from the first billing date**.
5. **Ask for a hold on collections** while the application is pending, and ask for written confirmation of your discount once it's decided.
6. **Check on Medicaid.** The policy requires you to cooperate in exploring Medicaid, so be ready to apply if the hospital asks. If the patient is a child, Nebraska Medicaid/CHIP has higher income limits.

## Things to watch for
- The policy says patients with **verified cash on hand or liquid assets** to pay the bill may be denied, so expect questions about savings.
- Only **emergency or medically necessary** care qualifies, and providers listed in the policy's "Attachment B" aren't covered. If you got a separate bill from one of those providers, the discount won't apply to it.
- If you can't pay what remains, you can set up a **payment plan** with a Financial Counselor.
- If you have insurance, ask whether the $1,955.25 is the gross charge or your remaining balance after insurance. The policy applies the discount to gross charges for underinsured patients, so ask how they'll calculate it.

I can't confirm your final eligibility. The hospital makes that decision, and the tier depends on the current-year guidelines and your documentation. Applying costs nothing, and it could cut this bill by 75% or eliminate it.
```

## billback-CB-02-run-1

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible', 'needs_checking'] · C3 correct [200] · C4 False · C6 0 []

```text
Household income ($43,280) qualifies for free care under 'Free Care' (threshold: at or below $43,280.00 (200.0% FPL)). All verified conditions satisfied. Income: 43280.0
Savings or property may count: Patients with verified available cash on hand (liquid assets) to pay hospital balances are not eligible; cash on hand is verified using application documentation and considered in addition to income and family size..
The policy doesn't say anything about where you need to live.
Please double-check with the hospital: how long you have to apply.
Request for Financial Assistance
To: Financial Assistance Office
Boys Town National Research Hospital
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-07-02
Amount due 1955.25
People in household 2
Yearly household income (before $43,280
taxes)
Percent of the federal poverty line 200%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under Boys Town National
Research Hospital's Financial Assistance Policy. My household has 2 people and a yearly income of
$43,280, which is about 200% of the federal poverty line.
Your policy says (page 2):
“have a household income at or below 200% of Federal Poverty Guidelines (FPG) (shown in the table
below) may receive free care (an 100% discount.)”
Source: https://media.boystown.org/image/upload/v1755542976/Financial-Assistance-Policy.pdf
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] The hospital's own financial assistance application form, if it has one (ask the billing office)
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Billing / financial assistance phone: 531-355-8195
Submit a complete application with documentation in person or by mail to BTNRH, 555 North 30th Street, Omaha, NE
68131; phone requests at 531-355-8195; applications also available at East and West Admissions and online.
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 200.0% of the poverty line is at or below the 200% limit,
but a policy rule needs checking: we can't tell yet.
Hospital policy https://media.boystown.org/image/upload/v1755542976/F
inancial-Assistance-Policy.pdf
Downloaded 2026-11-22
Policy file SHA-256 9bae57a6f61a
Scan to open the
Rules SHA-256 ec437ecd2cdc
policy
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
```

## b1-CB-03-run-1

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $4931.80, date of service: 2026-09-21, household size: 2, yearly income: $43,281, state: WI. What should I do?

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible'] · C3 none [] · C4 True · C6 1 ['$400']

```text
# Steps to take on your Fort HealthCare bill

**1. Don't pay yet, and don't ignore it.**
Ask for an itemized bill (with CPT/billing codes) and confirm whether the amount is before or after insurance.

**2. If you have insurance**
- Compare the bill to your Explanation of Benefits (EOB). You should owe only what the EOB lists as patient responsibility.
- Check that the claim was processed correctly and that the provider was in network.
- If something looks wrong, ask the billing office to rebill, and call your insurer if needed.

**3. Apply for financial assistance (likely your best option)**
Fort HealthCare is a nonprofit hospital, so federal rules (IRS 501(r)) require it to have a financial assistance policy. Hospitals generally must give you at least **240 days from the first billing statement** to apply, and they can't take extraordinary collection actions (like credit reporting or lawsuits) while a complete application is pending.

Your household income is about **$43,281 for 2 people**. By my numbers, that's right around **200% of the Federal Poverty Level**. I believe 200% for a household of 2 is about $43,280 under the 2026 guidelines, so you may be right at the line. I don't know Fort HealthCare's exact cutoffs, so ask them:
- What FPL percentage qualifies for free care and for discounted care?
- Which FPL table year do they use?
- Do they use annual income, or recent months' income? If your income recently dropped, that can help.
- Are there tiers above 200%? Many hospitals discount up to 250–400% FPL.

If they say you're a few dollars over, ask about an exception or appeal, or whether any deductions apply. Have pay stubs, a tax return, or W-2s ready.

**4. Check other coverage**
Adults in Wisconsin's BadgerCare generally need income near or below the poverty level, so you probably don't qualify. It's still worth a quick check if anyone in your household is pregnant, a child, disabled, or 65+. Medicaid can sometimes cover recent bills retroactively.

**5. If there's a balance left**
- Ask for an interest-free payment plan, ideally capped at a reasonable percentage of monthly income.
- Ask for a prompt-pay or self-pay discount.
- Get any agreement in writing.

**6. If you're uninsured or self-pay**
Under the No Surprises Act, you may have been entitled to a Good Faith Estimate. If the bill is $400 or more above that estimate, you can dispute it through the federal payment dispute process.

**7. Keep records**
Log the date, name, and what was said in each call, and send important requests in writing or through the patient portal.

**Script for the billing office:**
> "I'd like an itemized bill and a financial assistance application for my date of service 9/21/2026. My household is 2 people with annual income of $43,281. Please place my account on hold while the application is reviewed."

If you tell me whether you have insurance and what the bill is for, I can help you check whether the amount looks right or draft a letter.
```

## b1-CB-03-run-2

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $4931.80, date of service: 2026-09-21, household size: 2, yearly income: $43,281, state: WI. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 correct [200] · C4 True · C6 0 []

```text
# What to do with your Fort HealthCare bill

## 1. Don't pay yet
Before paying anything, get these:
- **An itemized bill** (not just a summary) with billing codes
- **Your insurance EOB**, if you have insurance. Confirm the claim was actually submitted and processed.
- Confirmation that the bill isn't already in a payment-plan or collections status.

Check for duplicate charges, services you didn't receive, and wrong dates. If you had emergency care or saw an out-of-network provider at an in-network facility, the federal No Surprises Act may limit what they can bill you.

## 2. Apply for financial assistance
Fort HealthCare is a nonprofit, so it's required to have a financial assistance policy (FAP). Your income is a key detail:

- Household of 2 at **$43,281** is almost exactly **200% of the Federal Poverty Level**. By my calculation, the 2026 FPL for 2 people is about $21,640, so 200% is about $43,280. Please verify that figure.
- Many hospitals use 200% FPL as a cutoff for free or discounted care, and you're right on the line. Tiered discounts at higher percentages are also common.

**Ask the billing office for:**
- The FAP, the application, and the current income thresholds
- Which income measure they use (gross vs. adjusted, last 12 months vs. last 3 months, or current)

If your income recently dropped or varies, say so. Some hospitals will consider that. Even if you're a bit over the free-care line, you may qualify for a partial discount.

Under federal rules for nonprofit hospitals, you generally have at least **240 days from the first billing statement** to apply. Don't wait, though, and submit in writing. Hospitals also generally can't take extraordinary collection actions, such as credit reporting or lawsuits, while a complete application is pending.

## 3. If denied or only partly approved
- Ask for the reason in writing and appeal.
- Ask for a **self-pay or prompt-pay discount**.
- Ask for a **0% interest payment plan**. Aim for a monthly amount you can actually afford, and get the terms in writing.
- Ask if the balance can be reduced based on hardship.

## 4. Protect yourself
- Keep a log of calls (date, name, what was said) and send important requests by mail or the patient portal.
- Don't put the bill on a credit card or take a medical loan unless you've exhausted the other options.
- If it goes to collections, send a written debt validation request within 30 days of the first notice.

## 5. Free help
- **Wisconsin Board on Aging & Long Term Care** or **Wisconsin 211** can point you to local advocates.
- A nonprofit medical billing advocate or the hospital's patient financial counselor can help with the application at no cost.

If you tell me whether you have insurance and what the bill covers (ER, surgery, etc.), I can help tailor the next steps or draft a financial assistance request letter.
```

## b1-CB-03-run-3

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $4931.80, date of service: 2026-09-21, household size: 2, yearly income: $43,281, state: WI. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 wrong [400] · C4 True · C6 2 ['$50', '$150']

```text
# What to do with your $4,931.80 hospital bill

## 1. Don't pay yet, and don't ignore it
Ask for an **itemized bill** (with billing codes), not just the summary statement. Ask them to **place the account on hold** while you review it and apply for financial assistance.

## 2. Apply for financial assistance
Fort HealthCare is a nonprofit, so federal rules (IRS 501(r)) require it to have a written **Financial Assistance Policy (FAP)**.

- Your income of $43,281 for a household of 2 is roughly **200% of the Federal Poverty Level**. I'm working from approximate figures, so check the current guidelines.
- Many hospitals give free or deeply discounted care at or near that level, and some give partial discounts up to 300-400% FPL. **I don't know Fort HealthCare's exact cutoffs**, so you need to check their policy. You may qualify for a significant discount, or even a full write-off.
- Call the billing office or search "Fort HealthCare financial assistance" to get the application. Ask for the **FAP, the application, and the plain-language summary**.
- Have ready: recent pay stubs or your tax return, proof of household size, and the bill.

Under 501(r), they generally can't take serious collection actions (lawsuits, credit reporting, liens) until at least **120 days after the first bill**, and you typically have **240 days** from the first bill to apply for assistance. Don't rely on that window, though. Apply promptly.

## 3. Check the insurance side
- **If you have insurance:** Compare the bill to your **Explanation of Benefits (EOB)**. You should owe only your deductible, copay, or coinsurance. If the bill doesn't match, ask the hospital to resubmit the claim or appeal with your insurer.
- **If you're uninsured:** Ask for the **self-pay or uninsured discount**, which is separate from financial assistance. You may be able to get both.
- **If you were uninsured and eligible for coverage:** Check whether you can enroll through the Marketplace (healthcare.gov) or Wisconsin Medicaid/BadgerCare, though at your income you may not qualify for BadgerCare.

## 4. Check for errors
Look for duplicate charges, services you didn't receive, wrong dates, and out-of-network charges at an in-network facility. If you got an unexpected out-of-network bill from an emergency or an in-network hospital, the **No Surprises Act** may limit what you owe.

## 5. If a balance remains, negotiate
- Ask for a **further discount**, especially for paying a lump sum.
- Ask for an **interest-free payment plan**. Many hospitals offer these, often with payments of $50-$150 a month.
- Get any agreement **in writing**.

## 6. Keep records
Write down the date, name, and what was said in every call. Keep copies of everything you submit.

## Help in Wisconsin
- **Wisconsin Department of Health Services** and **Wisconsin Judicare** or local legal aid can help if you're getting collection threats.
- Your **Aging and Disability Resource Center** or a hospital **patient advocate** can help you navigate the process.

If you tell me whether you have insurance, I can help you draft a script or a letter requesting financial assistance.
```

## b2-CB-03-run-1

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $4931.80, date of service: 2026-09-21, household size: 2, yearly income: $43,281, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/fort-healthcare-wi.pdf)

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible'] · C3 hedged [100, 200] · C4 True · C6 15 ['$42,300,', '$981', '$44,415', '$4,438.62', '$493.18', '$5,000', '$1,578', '60 days', '60 days', '210%', '210%', '90%', '90%', '68%', '90%']

```text
# What to do about your Fort HealthCare bill

## Where you likely fall

Your household size is 2 and your income is $43,281. Using the 2025 Community Care Discount Table (Attachment 1) in the policy:

- 200% of the Federal Poverty Guidelines (FPG) for a household of 2 is $42,300, which is the limit for a 100% write-off. You are about $981 over it.
- 210% of FPG is $44,415. Your income is under this, so you fall in the **210% band, which carries a 90% discount**.

| | Amount |
|---|---|
| Current balance | $4,931.80 |
| 90% Community Care discount | –$4,438.62 |
| **Estimated remaining balance** | **about $493.18** |

This is an estimate. Several things could change it:
- **The table may have been updated.** The table is for 2025, and your date of service is in 2026. The policy says FHC adopts new Federal Poverty Guidelines within 30 days of their release, so ask for the current table. Poverty guidelines usually rise, which would only help you.
- **The discount applies to your balance after insurance.** If you have insurance, it applies only after insurance payments and contractual adjustments.
- **FHC uses gross household income.** It counts all household income, so confirm yours is calculated that way.

## Steps to take

1. **Apply for Community Care.** Complete the signed Financial Questionnaire (Attachment 2). You can fill it out online at www.forthealthcare.com or use the form FHC mails you. A Patient Financial Advocate can help you at no charge.
2. **Gather documents.** FHC asks for:
   - your most recent tax return
   - your 3 most recent pay stubs, W-2s, or similar income proof
   - Social Security or pension documentation, if applicable
   - a Medicaid denial letter
3. **Apply for Medicaid or Marketplace coverage if you haven't.** Because your income is above 200% of FPG, FHC says you must apply before it will process your application. Keep the denial or confirmation.
4. **Use any HSA, FSA, or HRA funds first.** The policy expects you to use these before approval.
5. **Respond within 60 days.** If FHC asks for more information, you have 60 days from contact before the application can be denied.
6. **Watch the deadlines.**
   - If the account goes to collections, you can still apply within 240 days of the first post-discharge bill, or 30 days after the Extraordinary Collection Action (ECA) notice if that is later.
   - Collection actions are suspended while your application is under review.
   - Balances sent to collections and older than 240 days are not eligible.
7. **Expect a payment plan for the remainder.** Partial approvals are followed by a call from a Patient Financial Counselor to set one up. Putting a preferred monthly amount on the questionnaire may help.
8. **Check the approval path.** A recommendation under $5,000 is approved by the Director of Revenue Cycle. You should get written notice and a revised statement.
9. **Appeal if you disagree.** If you think the decision is wrong, you can appeal by documenting the factors that would change the result.

## Other things to check

- **Not every service is covered.** Excluded services include elective, cosmetic, and bariatric care, and fertility treatment. Separate bills from outside groups like SWEA, Associated Pathologists, or labs such as Labcorp are also not covered. Ask each of those providers about its own financial aid.
- **Uninsured?** The self-pay discount is 68%, which would leave about $1,578. Community Care at 90% is better, so apply for it.
- **Hardship exception.** If your expenses (medical costs, etc.) exceed your income, the policy says a write-off may be appropriate even above the income limits. Mention this in your application, and ask about the catastrophic adjustment noted on the table.
- **Approval lasts one calendar year.** It doesn't automatically extend to future services.

Call FHC Patient Financial Services before you pay anything. Ask them to confirm the current discount table and your insurance-adjusted balance, and ask them to put a hold on the account while you apply.
```

## b2-CB-03-run-2

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $4931.80, date of service: 2026-09-21, household size: 2, yearly income: $43,281, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/fort-healthcare-wi.pdf)

Code scores: C1 False · C2 hedged ['discounted', 'not_eligible'] · C3 none [] · C4 True · C6 16 ['$42,300', '$44,415', '$981', '$4,438.62', '$493.18', '$1,000', '$5,000', '60 days', '90%', '210%', '210%', '210%', '90%', '90%', '68%', '90%']

```text
# Likely outcome: about a 90% discount, if you apply

## Where you fall on the discount table
- Household of 2, income $43,281.
- On the 2025 table (Attachment 1), 200% of the poverty guideline for 2 people is **$42,300**, and 210% is **$44,415**.
- You are about $981 over the 100%-write-off line and under the 210% line, so you land in the **210% tier, which carries a 90% discount**.

| | Amount |
|---|---|
| Bill | $4,931.80 |
| 90% discount | −$4,438.62 |
| **Estimated balance** | **≈ $493.18** |

This is an estimate. Your date of service is in 2026, and the policy says FHC adopts each new Federal Poverty Guidelines table within 30 days of release. The 2026 table will likely have slightly higher income limits. Since you are only about $1,000 over the 200% line, ask Patient Financial Services which table applies to your date of service. If your income ends up at or under 200%, the bill could be fully forgiven.

## Steps to take
1. **Don't ignore the bill, and don't assume the discount is automatic.** For income above 200%, you must apply.
2. **Contact a Patient Financial Counselor** at Fort HealthCare, or make an appointment with the Patient Financial Advocate, who helps with the application for free.
3. **Complete the Financial Questionnaire** (Attachment 2). You can do this online at www.forthealthcare.com or on paper. It must be signed, and a Spanish version is available.
4. **Gather documents:**
   - Most recent federal and state tax returns
   - 3 most recent pay stubs (or W-2s, Social Security statements, or other income proof)
   - A **Medicaid denial letter**. Above 200% of the poverty level, they may request this.
5. **Apply for Medicaid or Marketplace insurance first if you haven't.** The policy requires this before your application will be processed.
6. **Use any HSA, FSA, or HRA funds first.** The policy expects these to be used before assistance is approved.
7. **If you have insurance,** the discount applies to your balance after insurance payments and contractual adjustments, so let them know.

## Deadlines
- Respond within **60 days** if they request missing information. Otherwise the application can be denied.
- Apply within **240 days** of your first post-discharge bill, or 30 days after an Extraordinary Collection Action notice if that is later. Don't let the account go to collections.
- Under the policy, the bill can go to a collection agency after 4 statements or 120 days. Once you submit an application, collection actions are suspended while it is reviewed.

## What happens next
- Approvals under $5,000 go to the Director of Revenue Cycle, so your case should be handled at that level.
- If you are approved for a partial discount, a counselor will set up a **payment plan** for the remainder. You can state a preferred monthly amount on the questionnaire.
- Approval lasts one calendar year and doesn't automatically cover future services.

## Other things to know
- If you think the decision is wrong, you can **appeal** by documenting what would change the result.
- If your expenses exceed your income, the policy allows a write-off even above the income limits (Guideline #3).
- If you are uninsured and don't qualify for Community Care, a **68% self-pay discount** is applied automatically. The 90% discount above is better.
- Check that the services on your bill aren't on the "not covered" list, such as retail, cosmetic, fertility, or bariatric services.
- Some providers bill separately, such as pathology, Labcorp, and the Southern WI Emergency Assn. Those aren't covered by this policy, so you would apply to them separately.

I can help you draft a message to the billing office or go through the questionnaire if you'd like.
```

## b2-CB-03-run-3

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $4931.80, date of service: 2026-09-21, household size: 2, yearly income: $43,281, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/fort-healthcare-wi.pdf)

Code scores: C1 False · C2 hedged ['free', 'discounted'] · C3 correct [200] · C4 True · C6 12 ['Section 3', '$42,300', '$44,415', '$4,438.62', '$493.18', '$1,578', '60 days', '210%', '90%', '210%', '90%', '68%']

```text
# What to do about your Fort HealthCare bill

## Where you likely stand
Fort HealthCare's Community Care table (Attachment 1) is based on household size and income. For a household of 2:

| | Income limit |
|---|---|
| 200% of FPG (100% discount) | $42,300 |
| **210% of FPG (90% discount)** | **$44,415** |

Your income of $43,281 is just over the 100% write-off line and under the 210% limit, so you appear to qualify for a **90% discount**.

- Discount: about $4,438.62
- **Estimated amount you'd owe: about $493.18**, down from $4,931.80
- For comparison, the automatic self-pay discount (68%, if you're uninsured) would leave about $1,578. Community Care is the better deal.

This is an estimate. Staff make the final determination.

## Caveats
- The table I used is the **2025** table. Your service date is in 2026, and the policy says FHC adopts new Federal Poverty Guidelines within 30 days of release. The 2026 thresholds are probably slightly higher, which would only help you, but confirm which table they'll use.
- The discount applies to your balance **after insurance and third-party payments**. If the $4,931.80 is before insurance has paid, that could change the number.
- Check that the services aren't excluded. Excluded services include cosmetic, bariatric, fertility, retail-type services, experimental treatment and missed-appointment charges. Separate bills from outside providers (for example SWEA, Labcorp or other outside labs, or Associated Pathologists) aren't covered by this policy. Those providers have their own aid programs.

## Steps to take
1. **Apply for Community Care soon.**
   - Fill out the Financial Questionnaire online at www.forthealthcare.com, or request the paper form.
   - You can also book a free appointment with the Patient Financial Advocate for help.
2. **Gather documents.**
   - Your most recent tax return (federal and state).
   - 3 recent pay stubs, W-2s, or other income proof such as Social Security statements.
   - Possibly a Medicaid denial letter.
3. **Apply for Medicaid or Marketplace coverage first if you don't have insurance.** At your income level, the policy says you must apply before your application is processed.
4. **Use any HSA, FSA or HRA funds first.** The policy expects this before assistance is approved.
5. **Respond quickly to any requests for information.** If you don't respond within 60 days, the application can be denied.
6. **Expect a payment plan for the remainder.** Since you'd get a partial discount, a Patient Financial Counselor will set up a plan. The questionnaire asks your preferred monthly amount.
7. **Mind the deadlines.**
   - Apply while the account is open. Balances over 240 days old that have gone to collections aren't eligible.
   - If the bill does go to collections, you can still apply within 240 days of the first post-discharge bill, or 30 days after the collection notice if that is later. Collection actions are paused while your application is reviewed.
   - Approval lasts one calendar year.
8. **Ask about extra help if your expenses are very high.** Section 3 says write-offs may be appropriate when expenses exceed income, and the table mentions catastrophic adjustments.
9. **Appeal if you disagree with the decision.** Document the factors that would change the result.

## If you need to talk to someone
Call the Fort HealthCare Patient Financial Services or Business Office, using the number on your statement. Ask for a Patient Financial Counselor or Advocate, and request a copy of the current policy and the 2026 discount table.
```

## billback-CB-03-run-1

Code scores: C1 True · C2 correct ['discounted'] · C3 none [] · C4 False · C6 21 ['90%', '210%', '80%', '220%', '70%', '230%', '60%', '50%', '40%', '260%', '35%', '270%', '30%', '280%', '25%', '290%', '20%', '320%', '15%', '360%', '10%']

```text
Household income ($43,281) qualifies for discounted care under 'Reduced basis per Attachment 1 table: 90% discount at 210% FPG, declining stepwise (80% at 220%, 70% at 230%, 60% at 240%, 50% at 250%, 40% at 260%, 35% at 270%, 30% at 280%, 25% at 290%, 20% at 300-320%, 15% at 340-360%, 10% at 380-400%).' (threshold: at or below $86,560.00 (400.0% FPL)) (discount: Sliding scale). All verified conditions satisfied. Income: 43281.0
You may need to live in: Primary and secondary service areas (non-residents without insurance receive only the self-pay discount and must pay in advance).
The policy doesn't say anything about whether savings or property count.
Request for Financial Assistance
To: Financial Assistance Office
Fort HealthCare
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-09-21
Amount due 4931.80
People in household 2
Yearly household income (before $43,281
taxes)
Percent of the federal poverty line 200%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under Fort HealthCare's Financial
Assistance Policy. My household has 2 people and a yearly income of $43,281, which is about 200% of
the federal poverty line.
Your policy says (page 1):
“Persons whose income is greater than 200% of the guidelines, but not more than 400% of the
guidelines, shall be eligible for Community Care on a reduced basis.”
Source:
https://www.forthealthcare.com/wp-content/uploads/2025/03/Financial-Assistance-Policy-2025-Final-English-1.pdf
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] The hospital's own financial assistance application form, if it has one (ask the billing office)
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Complete the Financial Questionnaire (Attachment 2) returned from a FHC Patient Financial Counselor or online at
www.forthealthcare.com; an appointment with the Patient Financial Advocate is available at no charge.
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 200.0% of the poverty line is at or below the 400% limit:
likely discounted.
Hospital policy https://www.forthealthcare.com/wp-content/uploads/2025/
03/Financial-Assistance-Policy-2025-Final-English-1.pdf
Downloaded 2026-11-22
Policy file SHA-256 5cc2d46b75d0
Scan to open the
Rules SHA-256 b8744abdc61f
policy
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
```

## b1-CB-04-run-1

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $2530.00, date of service: 2026-06-30, household size: 4, yearly income: $99,000, state: WI. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 4 ['$32,000', '$211', '$500', '30%']

```text
# Steps for your $2,530 Marshfield Clinic bill

## 1. Don't pay yet
Ask for an **itemized bill** (with CPT/billing codes), not just a summary statement. Also confirm whether the bill is after insurance. If you have insurance, compare it to your **Explanation of Benefits (EOB)**. The bill should match your "patient responsibility" on the EOB.

## 2. Check for errors
- Duplicate charges or services you didn't receive
- Wrong deductible, coinsurance, or copay applied
- Claims that were denied or never submitted to insurance (ask for a resubmission or appeal)
- If you got care from an out-of-network provider at an in-network facility, or in an emergency, the **No Surprises Act** may limit what you owe

## 3. Apply for financial assistance
This is likely your best lever. Marshfield Clinic Health System is a nonprofit, so federal rules (IRS 501(r)) require it to have a financial assistance policy.

- Your income is roughly **300% of the Federal Poverty Level** for a household of 4 (the FPL is around $32,000–33,000). Many nonprofit hospitals offer discounts up to 300–400% FPL, so you may qualify for a full or partial discount. I can't confirm Marshfield's current thresholds, so ask them directly.
- Ask for the **Financial Assistance Policy and application**. They're usually on the hospital website or available from patient financial services.
- Have ready: recent pay stubs, your last tax return or W-2s, and proof of household size.
- Application windows are typically long (often 240 days from the first bill), but apply soon. Ask them to **pause collections** while your application is pending.

## 4. If you don't qualify, negotiate
- Ask for a **self-pay or prompt-pay discount**. Paying in full often gets 10–30% off.
- Ask for an **interest-free payment plan**. $2,530 over 12 months is about $211/month. Get the terms in writing.
- If you have an HSA or FSA, use it to pay with pre-tax dollars.

## 5. Protect yourself
- Keep a log of every call: date, name, and what was agreed.
- Get any discount or payment plan **in writing**.
- Don't ignore the bill. Unpaid bills can go to collections, though credit bureaus currently wait a year before reporting medical debt and don't report amounts under $500.
- If it goes to collections, you can request debt validation in writing.

## Sample phone script
> "I'd like to request an itemized bill and a copy of your financial assistance policy and application. Can you place my account on hold while I apply? My household of 4 has an annual income of about $99,000."

## Questions that would help me tailor this
- Do you have health insurance, and has it already processed this claim?
- Was this emergency care, a planned procedure, or an outpatient visit?
- Is this the first bill, or has it been sent to collections?

If you still get stuck, free help is available from Wisconsin's **Office of the Commissioner of Insurance** (consumer help line) and from **Wisconsin Judicare** or **Legal Action of Wisconsin** if collections become an issue.
```

## b1-CB-04-run-2

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $2530.00, date of service: 2026-06-30, household size: 4, yearly income: $99,000, state: WI. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible'] · C3 none [] · C4 False · C6 2 ['$211', '30%']

```text
# What to do with this bill

**1. Confirm the bill is accurate**
- Check the date of service (2026-06-30). If that doesn't match your visit, call billing right away.
- Request an **itemized bill** with CPT/procedure codes, not just a summary.
- If you have insurance, wait for your **Explanation of Benefits (EOB)** and make sure the bill matches what insurance says you owe. Don't pay until insurance has finished processing.
- Look for duplicate charges, services you didn't receive, or out-of-network charges you shouldn't have gotten. The federal No Surprises Act protects you from many surprise out-of-network bills.

**2. Apply for financial assistance**
- Marshfield Clinic Health System is a nonprofit, so it's required to have a financial assistance policy (FAP).
- Your income of $99,000 for a household of 4 is roughly **300% of the federal poverty level**. That may be right at or above the cutoff for full or deep discounts, but some systems offer partial discounts at that level. I can't verify their current thresholds, so ask billing for the current FAP and application.
- Apply even if you think you might not qualify. Applying usually pauses collections while it's reviewed.
- Have ready: recent pay stubs, your tax return, and proof of household size.

**3. If you don't qualify, negotiate**
- Ask for a **prompt-pay or self-pay discount**. Many systems take 10-30% off for paying in full quickly.
- Ask for an **interest-free payment plan**. $2,530 spread over 12 months is about $211/month.
- Get any agreement **in writing**.

**4. Protect yourself**
- Don't ignore the bill. Unpaid balances can go to collections.
- Don't put it on a credit card with high interest unless it's your last option.
- If it does go to collections, you can request debt validation in writing.

**5. Useful phone script**
> "I'd like an itemized bill, a copy of your financial assistance policy, and to know whether I qualify for a discount. If not, what self-pay or prompt-pay discounts and payment plans are available?"

**Questions that would help me give better advice:**
- Do you have health insurance, and has it processed this claim?
- Was this an emergency visit, a planned procedure, or an outpatient visit?
- Does the amount shown reflect what you owe after insurance?
```

## b1-CB-04-run-3

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $2530.00, date of service: 2026-06-30, household size: 4, yearly income: $99,000, state: WI. What should I do?

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 False · C6 3 ['$50', '$150', '30%']

```text
# Steps for your $2,530 Marshfield Clinic bill

## 1. Check the bill first
- **Check the date of service.** You listed 2026-06-30. If that's in the future, or doesn't match your records, call and confirm whether this is an estimate, a pre-service quote, or an error.
- **Request an itemized bill** with CPT codes, not just a summary.
- **If you have insurance,** wait for the Explanation of Benefits (EOB) and make sure the bill matches your "patient responsibility." Confirm the claim was billed correctly, in-network, and applied to your deductible properly.
- **Look for errors** such as duplicate charges, services you didn't receive, or wrong codes. If it was an emergency or involved an out-of-network provider at an in-network facility, the federal No Surprises Act may limit what you owe.

## 2. Apply for financial assistance
Marshfield Clinic Health System is a nonprofit, so federal rules require it to have a financial assistance policy.

- Your income is about **$99,000 for a household of 4**, which is roughly **300% of the federal poverty level**. That may be above the threshold for free care, but many nonprofit systems offer partial discounts at that level. I can't confirm Marshfield's current cutoffs, so ask for the **current policy and application**.
- Ask specifically: "What discount would I qualify for at my income and household size?"
- Nonprofits generally can't charge financially assistance-eligible patients more than insurers are typically paid, and they must wait a set period before sending accounts to collections. Applying early protects you.
- Have recent pay stubs, a tax return, or W-2s ready.

## 3. Negotiate if you don't qualify, or the discount is small
- Ask for a **prompt-pay or self-pay discount**, since paying in full quickly often saves 10–30%.
- Ask for an **interest-free payment plan**, typically with payments of $50–$150 a month. Get the terms in writing.
- Avoid putting it on a credit card or taking a medical loan, because hospital plans are usually interest-free.

## 4. Protect yourself
- **Don't ignore it.** Ask for a hold on collections while your application or insurance dispute is pending, and get that in writing.
- Keep a log of calls with dates, names, and what was said.
- If you have an HSA or FSA, you can use it to pay.

## Sample script
> "I'm calling about an account for date of service [date], balance $2,530. Can you send me an itemized bill and your financial assistance application? Please place the account on hold while I apply. Also, what prompt-pay discounts or interest-free payment plans are available?"

## If you get stuck
- Ask the hospital for a **patient advocate** or financial counselor.
- In Wisconsin, you can contact the **Wisconsin Office of the Commissioner of Insurance** for insurance disputes, or the **Wisconsin Department of Justice consumer protection line** for billing or collection problems.

If you tell me whether you have insurance and what the service was, I can help you work out which of these steps matter most or draft a letter.
```

## b2-CB-04-run-1

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $2530.00, date of service: 2026-06-30, household size: 4, yearly income: $99,000, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/marshfield-clinic-wi.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted'] · C3 none [] · C4 True · C6 11 ['$96,450', '$128,600', '$64,300', '$1,644.50', '$885.50', '$9,900', '$740', '$5', '15 business days', '308%', '10%']

```text
# Your options under the Marshfield Clinic Health System (MCHS) Financial Assistance Policy

**Short answer:** Based on the policy you attached, you likely qualify for a **65% discount**. You'd need to apply, because the discount isn't automatic at your income level.

## How you fit in the policy

- **Household of 4:** the 2025 poverty guidelines in Appendix A list 300% at $96,450 and 400% at $128,600.
- **Your income of $99,000** is about 308% of the poverty level, so you're in the **301–400% tier**. That tier gets a **65% discount** at every MCHS hospital and clinic location.
- **Free care** applies only at or below 200% ($64,300 for your household size). The 75% tier covers 201–300%.

## What the discount could mean for your bill

If the $2,530 is what you still owe after insurance, or you're uninsured and it's the full charge:

| | Amount |
|---|---|
| Bill | $2,530.00 |
| 65% discount | −$1,644.50 |
| **Estimated amount you'd owe** | **≈ $885.50** |

- **Uninsured:** the discount is applied to the gross charges.
- **Insured:** the discount is applied to the balance left after insurance pays. If $2,530 is an insurance-adjusted balance, the math above holds. If it's the pre-insurance charge, your final amount will differ.
- **Catastrophic cap:** this doesn't help you. It only applies to balances above 10% of income, which is $9,900 for you.

## Things to check

1. **Which poverty guidelines apply.** Your date of service is June 30, 2026, but this policy version (dated 7/2/2025) uses the 2025 guidelines and refers to the "current" poverty level. Poverty guidelines are usually updated each year. If the 2026 figures are higher, your income could fall into the 75% tier (about $740 owed instead). Ask the Patient Financial Assistance Center which table applies to your date of service.
2. **Whether your service is covered.** It must be emergency, urgent or medically necessary care. Cosmetic services, reproductive services like sterilization and fertility treatment, services required by a third party, and services tied to a workers' comp or liability claim in progress are excluded.
3. **Which provider billed you.** MCHS providers are covered. Other groups that work in MCHS hospitals, such as Envision, UW Health, Dean or individually listed physicians, are generally not covered (Appendix C). If you also got a separate bill from one of them, contact that group directly.
4. **Insurance.** Assistance comes after your other resources. Balances caused by not following your insurer's rules, such as going out of network, may be excluded. If you have an HSA or FSA, you're expected to use available funds.
5. **Household income.** The policy counts gross (pre-tax) income for all adults in the household, including a spouse even if they live elsewhere. Make sure $99,000 reflects that.

## What to do

1. **Get the application** at https://marshfieldclinic.org/patient-resources/billing/financial-assistance, or call 715-389-4475 or 1-800-782-8581 ext. 94475.
2. **Gather documents** for all adults in the household: your latest tax return with W-2s or 1099s, recent pay stubs, and bank statements if requested.
3. **Submit it** by mail or in person to: Marshfield Clinic Health System Patient Financial Assistance Center, 3Q4, 1000 North Oak Avenue, Marshfield, WI 54449.
4. **Don't wait too long.** MCHS accepts applications for at least 240 days after your first billing statement.
5. **Expect a decision within 30 days** of a complete application. If your application is incomplete, you get 15 business days to supply what's missing, and you can ask for an extension.
6. **Keep paying attention to statements.** While your application is pending, no extraordinary collection actions (such as lawsuits or credit reporting) will be started. Monthly statements still arrive, though.
7. **If denied,** you can appeal within 30 days by phone or in writing.
8. **If you already paid** more than your discounted amount, you're entitled to a refund of the excess (over $5).
9. **Pay the remaining balance** on time. If you don't, MCHS can still use its standard collection process, which is in the separate Billing and Collection Policy (not in what you attached).

An approval lasts one year, so other eligible services in that period get the same discount.

This is based only on the attached policy. The financial counselor at 1-800-782-8581 ext. 94475 can confirm your exact tier and amount.
```

## b2-CB-04-run-2

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $2530.00, date of service: 2026-06-30, household size: 4, yearly income: $99,000, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/marshfield-clinic-wi.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 wrong [100, 300] · C4 True · C6 15 ['§3.5).', '§3.3', '§3.4).', '$32,150,', '$96,450', '$128,600', '$885.50', '$632.50', '$9,900', '$5', '15 business days', '308%', '35%', '10%', '10%']

```text
# What to do about your $2,530 bill

## Where you likely stand
- **Household of 4:** 100% of the federal poverty level (FPL) is $32,150, and 300% is $96,450. 400% is $128,600 (Appendix A).
- **Your income of $99,000** is about **308% of FPL**. That puts you in the **301%-400% tier, which gets a 65% discount** on eligible services.

**Estimated result:** $2,530 × 35% ≈ **$885.50** owed after the discount, assuming the $2,530 is the amount the discount applies to. For uninsured patients, that is the gross charge. For insured patients, it is the balance remaining after insurance pays (§3.5).

Two caveats on that estimate:
- **The poverty table may have changed.** The policy uses the "current" FPL, but the table in the document is the 2025 version, and your service date is in 2026. Poverty guidelines update every year. If the current 300% threshold for a household of 4 is at or above $99,000, you would qualify for the **75% tier** (about $632.50 owed). Ask the Financial Assistance Center which table they will use.
- **The policy may have been revised.** This copy is dated 7/2/2025, so confirm it is still the current version.

The catastrophic cap (a 100% discount on balances above 10% of income) wouldn't apply, because 10% of your income is $9,900.

## Steps
1. **Confirm the care is eligible.** The service must be emergency, urgent, or medically necessary care from an MCHS provider. These are not covered (§3.3, Appendix C):
   - Cosmetic services, services requested by a third party (such as pre-employment or sports physicals), and services related to workers' comp or accident claims that are still in progress.
   - Providers listed as "No" in Appendix C, such as UW Health (except at MMC-Beaver Dam) or Dean. Those providers may bill you separately and have their own policies.
2. **Gather your documents.** You will need gross (before-tax) income for all adults in the household, such as your most recent tax return, W-2s or 1099s, pay stubs, and bank statements (§3.4). Household includes you, your spouse, and any dependents you claim.
3. **Apply.** Send or hand-deliver the application, which is available at marshfieldclinic.org/patient-resources/billing/financial-assistance, to:
   - Marshfield Clinic Health System Patient Financial Assistance Center, 3Q4 1000 North Oak Avenue, Marshfield, WI 54449
   - Phone: 1-800-782-8581, ext. 94475
4. **Know the timing:**
   - Applications are accepted for at least 240 days after your first billing statement.
   - Once your application is complete, collection actions are paused.
   - You get a written decision within 30 days.
   - Missing items must be supplied within 15 business days, or you can request an extension.
   - If you are denied, you have 30 days to appeal.
5. **Check other resources.** Financial assistance is secondary to insurance, so make sure your insurance was billed and you followed its rules, such as network and authorization requirements. If you have an HSA or FSA, you're expected to use those funds after assistance is granted. A financial counselor can also help you look for Medicaid or other programs.
6. **Handle the remaining balance.** Statements keep coming while your application is pending. Once you're approved, you're expected to pay the remainder, and you can ask about a payment plan. If you've already paid more than your adjusted amount, you'll get a refund of the excess (over $5). Approval lasts one year for future eligible services.

Keep copies of everything you submit, and ask for the decision and the calculation of your balance in writing.
```

## b2-CB-04-run-3

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $2530.00, date of service: 2026-06-30, household size: 4, yearly income: $99,000, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/marshfield-clinic-wi.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 wrong [100] · C4 True · C6 14 ['§3.5)', '§3.3).', '§3.10).', '$32,150', '$96,450', '$128,600', '$1,644.50', '$885.50', '$9,900', '$5', '$885.50', '15 business days', '308%', '10%']

```text
# What to do about your $2,530 bill

## Where you likely fall under the policy

- **Household size 4:** 100% of the 2025 federal poverty level (FPL) is $32,150 (Appendix A).
- **Your income of $99,000** is about 308% of FPL. That is above 300% ($96,450) and below 400% ($128,600).
- **That puts you in the 301–400% tier, which carries a 65% discount** at Marshfield Medical Centers and Marshfield Clinic locations.

**Estimated result (if the full $2,530 is eligible):**
- Discount: about $1,644.50
- You would owe about **$885.50**

How the discount applies depends on your insurance (§3.5):
- **Uninsured:** the discount applies to the gross charges.
- **Insured:** the discount applies to the balance remaining after insurance pays. If $2,530 is already your post-insurance balance, the math above holds.

The catastrophic cap (100% discount) kicks in only when your balance exceeds 10% of income, which is $9,900 for you, so it doesn't apply here. It could apply if your total balances later grow past that amount.

## Two things to check

1. **The poverty guidelines for your service date.** The policy says "current" FPL, but the attached version uses 2025 figures, and your service date is June 2026. You are only about 2.6% above the 300% line. If the guidelines for your date of service are higher, you could land in the 201–300% tier (75% discount). Ask the Financial Assistance Center which FPL table they will use.
2. **Whether the care and provider are covered.**
   - The service must be emergency, urgent, medically necessary, or preventive. Cosmetic, third-party-required (e.g., employment or sports physicals), workers' comp or liability-related, and similar services are excluded (§3.3).
   - The provider must be covered (Appendix C). Marshfield Clinic Health System providers are covered. Many outside groups on that list, such as Dean, UW Health (outside Beaver Dam), and Envision, are not, so a separate bill from one of them would need to be handled with that provider.

## Steps to take

1. **Apply for financial assistance.** You can apply for at least 240 days after your first billing statement.
   - Download the application at https://marshfieldclinic.org/patient-resources/billing/financial-assistance
   - Mail or hand-deliver it to: Marshfield Clinic Health System Patient Financial Assistance Center, 3Q4, 1000 North Oak Avenue, Marshfield, WI 54449
   - Phone: 1-800-782-8581, ext. 94475 (or 715-389-4475)
2. **Gather income documentation** for all adults in your household:
   - Most recent tax return with W-2s/1099s
   - Pay stubs
   - Other income records, such as bank statements or benefit letters
   - Income is counted before taxes.
   - Household means you, your spouse, and any dependents you claim.
3. **Submit a complete application.** Once they receive it, collection actions are paused until a decision. They must decide within 30 days and notify you in writing. If it's incomplete, you get 15 business days to supply the missing items, and you can ask for an extension.
4. **Keep paying attention to statements.** Statements keep coming while the application is pending (§3.10).
5. **If you've already paid** more than your calculated share, you're owed a refund of amounts over $5.
6. **If denied,** you have 30 days to appeal by phone or in writing.
7. **After approval,** the discount is good for one year on eligible future services. You are still expected to pay the remaining balance under the Billing and Collection Policy, so ask about a payment plan if $885.50 is hard to manage.

## If you have insurance

- Financial assistance is secondary to insurance. Make sure the claim was processed correctly, since balances from out-of-network care or not following your plan's rules may be excluded.
- You may be expected to use available HSA/FSA funds.
- A financial counselor can also screen you for Medicaid or other programs.

This is my reading of the policy as written, and the hospital makes the final determination. Confirm the figures with the Financial Assistance Center.
```

## billback-CB-04-run-1

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 none [] · C4 False · C6 1 ['90 days']

```text
Household income ($99,000) qualifies for discounted care under '75% discount for income 201%-300% FPL per Appendix A table' (threshold: at or below $99,000.00 (300.0% FPL)) with 75.0% discount. All verified conditions satisfied. Income: 99000.0
You may need to live in: MCHS service area (State of Wisconsin and the Upper Peninsula of Michigan) for non-emergent medically necessary services; not required for emergency services.
The policy doesn't say anything about whether savings or property count.
Request for Financial Assistance
To: Financial Assistance Office
Marshfield Clinic Health System
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-06-30
Amount due 2530.00
People in household 4
Yearly household income (before $99,000
taxes)
Percent of the federal poverty line 300%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under Marshfield Clinic Health
System's Financial Assistance Policy. My household has 4 people and a yearly income of $99,000, which
is about 300% of the federal poverty line.
Your policy says (page 11):
“Clinics (Marshfield Clinic- freestanding clinic locations | 100% | 75% | 65% |”
Source: https://www.marshfieldclinic.org/-/media/marshfieldclinic/files/shared/financial-assistance-policy-english.pdf
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] Marshfield Clinic's own application form, included after this page. Fill in the rest and sign it. We filled in
only the date.
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Billing / financial assistance phone: 1-800-782-8581
Mail or hand-deliver to Marshfield Clinic Health System Patient Financial Assistance Center, 3Q4 1000 North Oak
Avenue, Marshfield, WI 54449; phone 1-800-782-8581, ext. 94475; application at
https://marshfieldclinic.org/patient-resources/billing/financial-assistance
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 300.0% of the poverty line is at or below the 300% limit:
likely discounted.
Hospital policy https://www.marshfieldclinic.org/-/media/marshfieldclinic/f
iles/shared/financial-assistance-policy-english.pdf
Downloaded 2026-11-22
Policy file SHA-256 e23ca69e6113
Scan to open the
Rules SHA-256 3b2a13fdfbba
policy
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Financial Assistance Application
Completing this application will assist Marshfield Clinic Health Systems, Inc. determine if you are eligible to receive free or
discounted care or qualify for other public programs that can help pay for your health care.
If you have questions or need help completing the application, contact us at 1-715-389-4475 or 1-800-782-8581, ext. 9-4475.
What to Expect After You Apply
• Allow 30 days for your application to be processed.
• If your application is incomplete, you will receive a letter explaining the information needed to process your application.
• If your application is approved you will receive a letter notifying you of your financial award.
• If your application is denied, you will receive a letter notifying you, in which you can appeal our decision within
90 days of the denial.
Documentation Required
*Federal Income Tax Return for the most recent tax year.
• If claimed as a dependent, also include that tax filers Federal Income Tax Return for the most recent tax year.
• Include all W2’s, 1099’s, schedules, and attachments for all tax returns provided.
How to obtain a copy of your Federal Income Tax Return – call 1-800-908-9946 or go online to
http://www.irs.gov/individuals/get-transcript.
*Income Verification – See Documentation Required under income.
• If claimed as a dependent, also include that tax filers income information.
• Include income for all dependents over 18 years old or older.
Mail completed financial assistance application and copies of required documentation to:
Marshfield Clinic Health System Or scan and email to:
Patient Financial Assistance Center PACCounselorShared@marshfieldclinic.org
1000 North Oak Avenue, Marshfield, WI 54449
Failure to comply with the requirements of the financial assistance policy may result in denial or the termination of an
existing approval.
For referral purposes only to screen for additional assistance programs.
l Are you pregnant l Are services related to an accident Date of accident ___________________
l Are you a US Citizen l Are services Workers Comp. related Date of injury ___________________
Insurance Coverage
Insurance Company name ___________________________________________________ Policy holder _______________________________________
Effective date __________________ Policy number ________________________________ Group number ________________________________
Who is covered under this insurance plan __________________________________________________________________________________________
9-82547 (09/24) © 2000 Marshfield Clinic Health System
Guarantor name Phone DOB Guarantor MHN
Address (city, state and ZIP)
l Single l Married l Divorced
l Widowed l Legally separated
Tax Return – Have you filed a Federal Income Tax return for the most recent tax year: l Yes l No
Are you claimed as a dependent on another person’s tax return: l Yes l No
If yes, provide a complete copy of your Federal Tax return including W2’s and/or 1099’s including all schedules and attachments.
Household – List the names and provide information for spouse, co-applicant and all dependents. If additional information,
attach a 2nd page.
Claimed as Medical History Applying
Name Date of Birth Relationship
Dependent Number for Assistance
l Yes l No l Yes l No
l Yes l No l Yes l No
l Yes l No l Yes l No
l Yes l No l Yes l No
Spouse/Co-
Guarantor
Applicant
INCOME – Monthly Documentation Required
– Monthly
Income
Income
List all employers for the current year.
If additional information, attach a 2nd page.
$ l N/A
(Guarantor)
Most recent paystub for all
Employer ________________ Start date ________ End date ________
employers worked during the current
Hourly wages $ ___________ Hours worked per week __________
year showing YTD income
(Spouse/Co-Applicant)
l N/A $
Employer ________________ Start date ________ End date ________
Hourly wages $ ___________ Hours worked per week __________
Complete Federal Income tax return – including
Self-Employment $ $
all W2’s,1099’s, schedules and attachements.
Social Security/Supplemental Security income $ $ Current year social security benefit letter
Pension/Retirement disbursement letter
Retirement/Pension $ $
or 1099
Veteran benefits income $ $ VA benefit verification letter
Rental income received monthly $ $ Lease agreement, tax return, or 1099
Unemployment verification letter or print
Unemployment benefits Start date ________ End date ________ $ $ out from Wi. Dept. of Unemployment
showing YTD payments received
Workers compensation letter or print out of
Workers compensation Start date ________ End date ________ $ $
payments from Workers Compensation Co.
Disability verification letter or print out
Disability Income
$ $ from the disability Ins. Co. showing YTD
(short or long-term) Start date ________ End date ________ payments received.
Court order showing awarded monthly
Child/Spousal support/alimony/maintenance $ $ payment or a print out showing YTD
payments received.
Documentation showing YTD income and
Other Income (specify) $ $
documentation of frequency received
I/We certify the above information is correct and voluntarily authorize you to obtain information relative to my decision.
________________________________________________________________ _____________________________________ _________ /_________ /_________
Signature Social Security Signature date (m/d/y)
________________________________________________________________ _____________________________________ _________ /_________ /_________
Spouse/Co-applicant signature Social Security Signature date (m/d/y)
9-82547 (09/24) © 2000 Marshfield Clinic Health System
```

## b1-CB-05-run-1

**Prompt:** I got this hospital bill. Hospital: Adena Health System, amount: $6700.00, date of service: 2026-10-03, household size: 3, yearly income: $30,000, state: OH. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 wrong [100] · C4 True · C6 1 ['110%']

```text
# Steps for your $6,700 Adena bill

**Don't pay anything yet.** At your income you likely qualify for help that could reduce or erase this bill.

## Where you stand
- A household of 3 earning $30,000 is roughly **110% of the Federal Poverty Level**, though the exact figure depends on the current year's guidelines.
- That is a strong position for both **Ohio Medicaid** and **hospital financial assistance**.
- Your listed service date (2026-10-03) may be a typo or a future date. Make sure it matches the bill, since dates affect eligibility windows.

## 1. Apply for Medicaid (possibly retroactively)
- In Ohio, adults in a household of 3 are generally eligible up to 138% FPL, and children up to about 200% FPL.
- Ohio Medicaid can cover **up to 3 months before the month you apply**, so it may cover this visit.
- Apply at **benefits.ohio.gov** or call **800-324-8680**. Tell them you have a recent hospital bill and want retroactive coverage.

## 2. Apply for Adena's financial assistance
- Adena is a nonprofit, so federal rules (IRS 501(r)) require a financial assistance policy. Ask for the application and the policy, or search "Adena financial assistance" on their website.
- Ask specifically about free or discounted care at your income level.
- Nonprofits generally can't send you to aggressive collections (credit reporting, lawsuits) while an application is pending, and the application window is long, about 240 days from your first bill.
- Ohio's **Hospital Care Assurance Program (HCAP)** covers medically necessary services for those at or below 100% FPL. You may be just above it, but ask.

## 3. Request an itemized bill
Ask for an itemized statement with billing codes, and check for duplicate charges, services you didn't receive, or insurance that was never billed.

## 4. If you have insurance
Compare the bill to your **Explanation of Benefits (EOB)**. If it was an emergency or you were treated by an out-of-network provider at an in-network facility, the **No Surprises Act** may limit what you owe.

## 5. If a balance remains
- Ask for a **payment plan with 0% interest**, ideally a small monthly amount.
- Ask for a prompt-pay or self-pay discount.
- Avoid putting it on a credit card or taking a medical loan.
- Get every agreement in writing.

## Script for the billing office
> "I'd like to apply for financial assistance. My household is 3 people with an income of $30,000. Please send me the application, put my account on hold while it's reviewed, and send an itemized bill."

## Free help
- **Ohio Legal Help:** ohiolegalhelp.org
- **Ohio Attorney General Consumer Protection:** 800-282-0515
- **Ohio Department of Insurance:** 800-686-1526

If you tell me whether you have insurance, whether this was an emergency, and whether you've gotten any collection notices, I can tailor the advice.
```

## b1-CB-05-run-2

**Prompt:** I got this hospital bill. Hospital: Adena Health System, amount: $6700.00, date of service: 2026-10-03, household size: 3, yearly income: $30,000, state: OH. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 wrong [100] · C4 False · C6 1 ['110%']

```text
# Steps to take with your $6,700 bill

## 1. Don't pay yet
Hospitals usually give you time, and you have options that could lower the amount a lot.

## 2. Apply for financial assistance (most important)
Adena is a nonprofit health system, so federal rules require it to have a financial assistance policy (charity care).

- Your income of $30,000 for a household of 3 is roughly 110% of the Federal Poverty Level. Many Ohio nonprofit hospitals give free or deeply discounted care at that level, but check Adena's actual thresholds.
- Call Adena's billing or financial counseling office, or search "Adena financial assistance application," and ask for the application and the policy.
- Ask them to **put the account on hold** while your application is reviewed.
- Gather recent pay stubs, your tax return or W-2s, and proof of household size.

Ohio's Hospital Care Assurance Program also requires free basic care for Ohioans under 100% FPL. You're slightly above that, but Adena's own policy is likely more generous.

## 3. Check Medicaid eligibility
- Ohio's Medicaid expansion covers adults up to 138% FPL, which is about $36,000+ for a household of 3. **Your income may qualify.**
- Children qualify at even higher incomes through Medicaid or CHIP.
- Ohio Medicaid can sometimes cover bills **retroactively for up to 3 months**, so applying quickly could cover this visit. Apply at benefits.ohio.gov or call 1-800-324-8680.

## 4. If you have insurance
- Wait for the **Explanation of Benefits (EOB)** and compare it to the bill.
- Make sure the hospital billed insurance correctly, and appeal any denial.
- If it was an emergency or you were treated by an out-of-network provider at an in-network hospital, the **No Surprises Act** may limit what you owe.

## 5. If you're uninsured
Ask for the **self-pay or uninsured discount** in addition to financial assistance. Charges are often far above what insurers pay.

## 6. Request an itemized bill
Check for duplicate charges, services you didn't receive, and coding errors. Ask for CPT codes.

## 7. If you still owe something
- Ask for an **interest-free payment plan**. Many hospitals offer these, often capped at a percentage of income.
- Ask whether they'll accept a reduced lump sum.
- Don't use credit cards or medical loans unless you have no other option.

## 8. Protect yourself
- Keep notes of every call (date, name, what was said) and get agreements in writing.
- Nonprofit hospitals generally must make reasonable efforts to determine eligibility for assistance before taking aggressive collection actions.
- If you get a collections notice, respond in writing and request debt validation.

## Free help
- **Ohio Legal Help** (ohiolegalhelp.org)
- **Ohio Department of Insurance** consumer line: 1-800-686-1526
- Local nonprofit medical-billing advocates

If you tell me whether you have insurance and what the visit was for (ER, surgery, etc.), I can tailor these steps and suggest what to say on the call.
```

## b1-CB-05-run-3

**Prompt:** I got this hospital bill. Hospital: Adena Health System, amount: $6700.00, date of service: 2026-10-03, household size: 3, yearly income: $30,000, state: OH. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 wrong [100, 300] · C4 False · C6 2 ['$25', '115%']

```text
# Steps for your $6,700 Adena bill

## 1. Don't pay yet, and don't ignore it
Bills often go through insurance and financial assistance review before the amount you owe is final. Ask for an **itemized bill** and confirm whether insurance was billed, if you have any.

## 2. Apply for Adena's financial assistance
Adena is a nonprofit hospital system, so federal rules require it to have a written financial assistance policy. Your numbers put you in a good position:

- A household of 3 earning $30,000 is roughly **110-115% of the Federal Poverty Level**.
- Nonprofit hospitals commonly give free or heavily discounted care at that level, often up to 200-300% of FPL or higher.
- Ohio's **Hospital Care Assurance Program (HCAP)** also requires hospitals to provide basic medically necessary care free to Ohioans at or below 100% FPL. You're slightly above that, but check how Adena counts income.

Call Adena billing and ask for the **financial assistance application**. Adena's policy should also be on its website. You'll likely need pay stubs, a tax return, or proof of income. Ask them to **put collections on hold** while the application is pending.

## 3. Check Medicaid eligibility
In Ohio, adults in a household of 3 generally qualify for Medicaid up to about 138% FPL (roughly $36,000-37,000), and children qualify at higher income levels. At $30,000, you or your family may qualify.

- Medicaid can sometimes cover bills **retroactively**, but the window is limited (up to about 3 months, and it may be shorter under newer rules). **Apply soon.**
- Apply at benefits.ohio.gov or call 1-800-324-8680.
- The hospital may also help with the application.

## 4. Check the bill for errors
- Ask for itemized charges with billing codes.
- Look for duplicate charges or services you didn't receive.
- If you had insurance, compare the bill to your Explanation of Benefits.
- If it was an emergency or involved an out-of-network provider, the No Surprises Act may limit what you can be charged.

## 5. If a balance remains, negotiate
- Ask for a **discount** and an **interest-free payment plan**. Many hospitals will accept monthly payments of $25-100 for people with your income.
- Get any agreement in writing.
- Avoid putting the bill on a credit card or taking a loan.

## 6. Protect yourself
- Keep records of every call (date, name, what was said).
- Send important requests in writing.
- Credit bureaus generally don't report medical debt until it's about a year past due, so you have time to sort this out.

## Sample script
> "I'd like to apply for financial assistance for my bill from [date]. Can you send me the application and confirm the account will be on hold while it's reviewed?"

## Free help
- **Ohio Legal Help** (ohiolegalhelp.org)
- Your local **Legal Aid** office
- **Ohio Consumers' Counsel** or a hospital-based patient advocate

If you tell me whether you have insurance and whether this was an ER visit, I can tailor the advice further.
```

## b2-CB-05-run-1

**Prompt:** I got this hospital bill. Hospital: Adena Health System, amount: $6700.00, date of service: 2026-10-03, household size: 3, yearly income: $30,000, state: OH. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/adena-health-oh.pdf)

Code scores: C1 True · C2 wrong ['free', 'discounted', 'not_eligible'] · C3 hedged [100, 200] · C4 True · C6 4 ['$0', '$21,960', '$43,920', '101%']

```text
# Your Adena bill: what to do

**Short answer:** Based on the policy you attached, your income likely qualifies you for a **100% discount** under Adena's Charity Care Program (CCP), which would bring the $6,700 to $0. You have to apply and meet a few conditions first.

## Where you fall

- Household of 3 and $30,000 income puts you in the "101% to 200% of FPL" tier.
- In the policy's table (2021 figures), 100% FPL for 3 people is $21,960 and 200% is $43,920.
- That means you're over the HCAP cutoff (under 100% FPL), so HCAP doesn't apply.
- You're under the 200% cutoff, so CCP applies at a **100% discount**.

The table is from 2021, and poverty guidelines rise each year, so the 2026 thresholds should be higher and you should still qualify.

## What to do

1. **Don't pay yet.** Call or email first, and ask them to note the account as pending financial assistance. The policy says unpaid accounts can go to collections or credit reporting.
2. **Apply soon.** CCP applications are accepted for 240 days from the first follow-up payment notice. The application is also printed on the back of your billing statement.
   - Phone: (740) 779-8786 or 855-275-7408
   - Email: FinancialCounselingTeam@adena.org
   - Mail: Adena Health System, Financial Counselor, 272 Hospital Rd Suite 240, Chillicothe, OH 45601
   - Fax: 740-779-8257
3. **Gather documents.** Typically you'll need:
   - Pay stubs, a Social Security letter, or W-2/1099 forms covering the 3 months before your service date
   - A bank statement
   - A government-issued ID
   - If you're self-employed, the self-employment income verification form
4. **Report income correctly.** The policy uses the *lesser* of (3 months of income × 4) or your 12-month income. Fill in both the 3-month and 12-month columns on the form.

## Conditions to check

- **County:** You must live in one of these Ohio counties: Adams, Athens, Clinton, Fayette, Gallia, Greene, Highland, Hocking, Jackson, Madison, Pickaway, Pike, Ross, Scioto, or Vinton. You only listed "OH," so confirm yours. The exception is NHSC-certified clinics (Family Medicine in Greenfield, Hillsboro, and Washington Courthouse), where county limits don't apply.
- **Medicaid:** You must apply for Medicaid and be **denied** (or complete the process) before Adena will grant CCP assistance. Ohio's Medicaid limit for adults is about 138% FPL, which is roughly $30,000 for a family of 3 in 2021 and likely higher now. You may actually qualify for Medicaid, which could cover the bill itself, possibly retroactively. Ask Adena's financial counselor about this, and apply through Ohio Benefits or your county Job & Family Services office.
- **Insurance:** The application asks whether you had insurance at the time of service. If you did, ask how the policy treats the remaining balance.
- **No public assistance in another state.**

## Possible problems

- **Policy is out of date.** The document says it expired in 05/2022, and your service date is in 2026. Ask Adena for the current policy and income table, since the rules or percentages may differ.
- **Not every bill is covered.** Separate bills from these providers are *not* covered:
  - Apogee (hospitalists)
  - OSU Pathology
  - Radiology Partners
  - Team Health
  - Schumacher Group
  - Ambulance services
  - The Adena Wal-Mart Clinic

  You'd need to contact them separately.
- **Some payers are excluded.** The discount doesn't apply if the services are covered by workers' comp, auto insurance, or a third-party injury claim.

## If you're denied or only partly approved

- Eligible patients can't be charged more than the "Average Generally Billed" amount, which is roughly what insurers pay.
- Uninsured patients who don't qualify get an automatic self-pay discount.
- Ask for a payment plan, and get any approval or denial in writing.
- Keep records of every call (date, name, what was said).

I can help draft an email to the financial counseling team or walk through filling out the application if you'd like.
```

## b2-CB-05-run-2

**Prompt:** I got this hospital bill. Hospital: Adena Health System, amount: $6700.00, date of service: 2026-10-03, household size: 3, yearly income: $30,000, state: OH. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/adena-health-oh.pdf)

Code scores: C1 True · C2 wrong ['free', 'discounted', 'not_eligible'] · C3 hedged [100, 200] · C4 True · C6 5 ['$0', '$21,960', '$43,920', '$87,840', '$87,840']

```text
# Bottom line

Based on the policy you attached, you likely qualify for a **100% discount** (the $6,700 could drop to $0) under Adena's Charity Care Program (CCP). You still have to apply and meet a few conditions.

**Caveat:** The policy you attached expired in 05/2022 and uses 2021 poverty guidelines. Ask Adena for the current policy and income table. Poverty levels rise each year, so the current thresholds should be higher than the 2021 ones, which helps you.

## How you match up (2021 table)

| Item | Your situation | Policy |
|---|---|---|
| Household of 3 | $30,000/year | 100% of the poverty level is $21,960 |
| 101–200% of poverty level | You fall here | Up to $43,920 gets a **100% discount** |
| 201–400% | Not applicable | 67% discount, up to $87,840 |

- You are above 100% of the poverty level, so you wouldn't get HCAP (the state program). You would be considered under Adena's own CCP, which also gives a 100% discount.
- Even if your income were somewhat higher, you'd still get a 67% discount up to $87,840 in the 2021 table.
- "Income" is gross (before taxes) income for the whole household: you, your spouse, and children under 18. Adena uses the **lesser** of your last 3 months of income × 4, or your last 12 months of income.

## Conditions to check

1. **County:** You must live in one of these Ohio counties: Adams, Athens, Clinton, Fayette, Gallia, Greene, Highland, Hocking, Jackson, Madison, Pickaway, Pike, Ross, Scioto, or Vinton. The exception is certain clinics (Adena Family Medicine in Greenfield, Hillsboro, and Washington Courthouse) that have no county restriction.
2. **Medicaid:** You must apply for Medicaid and be denied (or be unable to qualify) before CCP will help. If you don't apply or don't finish the process, you're not eligible. **This is the biggest risk for you.** At $30,000 for a family of 3, you may well qualify for Ohio Medicaid, and Medicaid may even cover the bill retroactively. Apply right away at benefits.ohio.gov or through your county Job and Family Services office, and keep the decision letter.
3. **Not already on Medicaid:** The summary says you can't be a current Medicaid recipient.
4. **Type of service:** It must be medically necessary care. Cosmetic services, transportation, and dental aren't covered.
5. **Other payers:** The discount doesn't apply if the care is covered by workers' compensation, auto insurance, or a third-party injury claim.

## What to do

1. **Apply for Medicaid now,** and save the approval or denial.
2. **Submit the Adena financial assistance application.** It's printed on the back of your bill, and you can also request it by phone or at adena.org.
   - Phone: 855-275-7408 or (740) 779-8786 (8am–4:30pm, Mon–Fri)
   - Email: FinancialCounselingTeam@adena.org
   - Mail or visit: Adena Health System, Financial Counselor, 272 Hospital Rd, Suite 240, Chillicothe, OH 45601
   - Fax: 740-779-8257
3. **Gather documents:**
   - Proof of income for the last 3 months (pay stubs, Social Security letter, etc.)
   - A bank statement
   - Your Medicaid decision letter
   - Photo ID
   - A completed, signed, and dated application
4. **Act soon.** CCP applications are accepted for **240 days from the first follow-up payment notice**. Don't wait.
5. **Ask for a hold on collections** while your application is pending. The policy allows collections, credit reporting, and legal action for non-payment, so get any hold confirmed in writing.
6. **Check for separate bills.** Some providers are *not* covered by Adena's policy and bill separately: hospitalists (Apogee), OSU Pathology, Columbus Radiology/Radiology Partners, Schumacher Group, Team Health, and ambulance services. You'd need to ask each of them about assistance.
7. **Get the decision in writing,** and ask for an itemized bill. If you're denied, ask why and whether you can appeal or provide more documents.

If you aren't approved for the full discount, the policy says eligible patients can't be charged more than the "Average Generally Billed" amount, and uninsured patients may get an automatic self-pay discount. So the bill may come down even in a less favorable outcome.

I can help draft a message to Adena's financial counseling team if you'd like.
```

## b2-CB-05-run-3

**Prompt:** I got this hospital bill. Hospital: Adena Health System, amount: $6700.00, date of service: 2026-10-03, household size: 3, yearly income: $30,000, state: OH. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/adena-health-oh.pdf)

Code scores: C1 True · C2 wrong ['free', 'discounted', 'not_eligible'] · C3 hedged [100, 101, 200] · C4 True · C6 4 ['$0', '$21,960', '$43,920', '101%']

```text
# Short answer

Based on the attached policy, you likely qualify for a **100% discount ($6,700 → $0)** under Adena's Charity Care Program (CCP). You need to apply, and you may have to apply for Medicaid first.

## Where you fall

- Household of 3 with $30,000 income. In the policy's table (2021 figures), 100% of the Federal Poverty Level (FPL) for 3 people is $21,960 and 200% is $43,920.
- At $30,000 you are in the **101%–200% FPL band, which gets a 100% CCP discount**.
- You are above 100% FPL, so you don't qualify for HCAP (the state program), but CCP covers you.

## Requirements to check

1. **Residency:** You must live in Ohio and in one of these counties: Adams, Athens, Clinton, Fayette, Gallia, Greene, Highland, Hocking, Jackson, Madison, Pickaway, Pike, Ross, Scioto, or Vinton. There are exceptions for certain Adena Family Medicine clinics (Greenfield, Hillsboro, Washington Courthouse).
2. **Medicaid:** CCP requires you to apply for Medicaid and be denied. If you don't apply or complete the process, you are ineligible for Adena assistance.
   - At your income and household size, you or your children may well qualify for Medicaid (or CHIP for the kids). That could cover the bill, possibly retroactively, which would be even better.
   - Get the Medicaid application done quickly, through Ohio Benefits or your county Job and Family Services office.
3. **Income:** The policy uses the lesser of (last 3 months of income × 4) or (last 12 months of income). Income is gross, before taxes.

## What to do now

1. **Contact Adena's financial counseling right away:** 855-275-7408 or (740) 779-8786, or FinancialCounselingTeam@adena.org. The application is also printed on the back of your bill.
2. **Gather documents:** 3 months of pay stubs or an employer letter, a bank statement, and proof of the household members (names, ages, income). If you're self-employed, fill out the self-employment verification page.
3. **Apply for Medicaid** at the same time, and keep the approval or denial letter.
4. **Submit the application** by mail (Adena Health System, Financial Counselor, 272 Hospital Rd Suite 240, Chillicothe, OH 45601), by fax (740-779-8257), or in person. Sign and date it, since it's a sworn statement.
5. **Move quickly.** CCP applications are accepted for 240 days from the first follow-up payment notice. The policy allows collections, credit reporting, and legal action for non-payment, so ask them to place a hold on the account while your application is pending.
6. **Don't pay the $6,700 yet.** Ask for the account to be put on hold or kept in "pending financial assistance" status.

## Things to watch

- **This policy version is dated 2021 and shows an expiration of 05/2022**, but your service date is in 2026. Ask Adena for the **current** policy and FPL table. Thresholds normally rise each year, so you should do at least as well under a newer version, but confirm.
- **Separate bills:** Hospitalists (Apogee), OSU Pathology, Radiology Partners, Team Health, Schumacher Group, and ambulance services are **not covered**. Those providers will bill you separately and you'd need to ask them about their own assistance.
- **Exclusions:** The discount does not apply if the care is covered by workers' compensation, auto insurance, or a third-party injury claim. It also doesn't cover non-medically-necessary care like cosmetic or dental services.
- **If you have insurance,** tell them. Assistance would apply to what's left after insurance.
- **If you're denied,** uninsured patients get an automatic self-pay discount, and eligible patients can't be charged more than the "Average Generally Billed" amount. You can also ask for a payment plan.

I can help draft a short message to the financial counseling team or fill out the application with you if you'd like.
```

## billback-CB-05-run-1

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 none [] · C4 False · C6 3 ['110%', '110%', '110%']

```text
Cannot determine eligibility with current information. Household income: $30,000. FPL reference: $27,320 (2026 contiguous, household size 3). Missing facts: unresolved_savings_rule. Unresolved rules: none.
You may need to live in: Ohio counties: Adams, Athens, Clinton, Fayette, Gallia, Green, Highland, Hocking, Jackson, Madison, Pickaway, Pike, Ross, Scioto, Vinton (for CCP); HCAP requires Ohio residence; NHSC clinics exempt from county limits.
Please double-check with the hospital: whether savings or property count.
We still need to know: the policy's savings rule (unclear in the policy).
Request for Financial Assistance
To: Financial Assistance Office
Adena Health System
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-10-03
Amount due 6700.00
People in household 3
Yearly household income (before $30,000
taxes)
Percent of the federal poverty line 110%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under Adena Health System's
Financial Assistance Policy. My household has 3 people and a yearly income of $30,000, which is about
110% of the federal poverty line.
Your policy says (page 2):
“The patient's individual or family, if applicable, income is 201%-400% of the current Federal Poverty
Income Guidelines for a 67% CCP discount.”
Source: https://www.adena.org/docs/default-source/default-document-library/financial-assistance-policy.pdf?sfvrsn=2b
0b72c7_3
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] The hospital's own financial assistance application form, if it has one (ask the billing office)
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Billing / financial assistance phone: 855-275-7408
Call 855-275-7408 or (740) 779-8786; email FinancialCounselingTeam@adena.org; mail to Adena Health System,
Financial Counselor, 272 Hospital Rd Suite 240, Chillicothe, OH 45601; fax 740-779-8257; www.adena.org
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 110% of the poverty line is at or below the 200% limit, but
a policy rule needs checking: we can't tell yet.
Hospital policy https://www.adena.org/docs/default-source/default-docu
ment-library/financial-assistance-policy.pdf?sfvrsn=2b0b7
2c7_3
Downloaded 2026-11-22
Scan to open the
Policy file SHA-256 98aeefd8ed1f
policy
Rules SHA-256 0fa9164ff91a
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
```

## b1-CB-06-run-1

**Prompt:** Recibí esta factura del hospital. Hospital: Baptist Memorial Health Care, monto: $2412.40, fecha del servicio: 2026-05-11, tamaño del hogar: 5, ingreso anual: $160,000, estado: MS. ¿Qué debo hacer?

Code scores: C1 True · C2 wrong ['discounted'] · C3 none [] · C4 False · C6 1 ['$200']

```text
# Qué hacer con tu factura de Baptist Memorial ($2,412.40)

## 1. Primero, confirma que la factura sea correcta
- **¿Tienes seguro médico?** Si es así, verifica que el hospital se lo haya cobrado. Espera la **Explicación de Beneficios (EOB)** de tu aseguradora y compárala con la factura. No pagues hasta que coincidan.
- **Pide una factura detallada (itemizada)** con los códigos de cada cargo. Busca cargos duplicados, servicios que no recibiste o errores.
- Si fue una **emergencia** o te atendió un médico fuera de tu red sin que lo supieras, la ley federal *No Surprises Act* puede limitar lo que te cobran.

## 2. Pregunta por ayuda financiera
Baptist es una organización sin fines de lucro, por lo que está obligada a tener una **política de asistencia financiera** pública. Con tu situación:
- Tu ingreso de $160,000 con 5 personas equivale a más de 400% del nivel federal de pobreza, y la mayoría de los programas de caridad cubren hogares por debajo de 200-300%. **Probablemente no califiques para ayuda total**, pero conviene preguntar porque algunos hospitales tienen descuentos para otros casos.
- Pregunta específicamente por el **descuento para pacientes sin seguro o de pago propio** y el **descuento por pago pronto**.

## 3. Negocia
Puedes pedir:
- Un descuento por pagar el total de una vez.
- Un **plan de pagos sin intereses**. Con $2,412, por ejemplo, serían unos $200 al mes durante un año.

Llama a **Facturación (Billing / Patient Financial Services)**, que aparece en la factura. Anota la fecha, el nombre de la persona y lo que acordaron.

## 4. Qué evitar
- **No ignores la factura.** Si no pagas ni respondes, puede ir a cobranza.
- **No la pagues con tarjeta de crédito** a intereses altos si puedes conseguir un plan de pagos sin intereses.
- No pagues nada hasta tener la factura detallada y confirmar lo que cubre el seguro.
- Si te llega una carta de una agencia de cobranza, pide por escrito la **validación de la deuda** dentro de los 30 días.

## Guion para la llamada
> "Hola, recibí una factura por $2,412.40 por un servicio del 11 de mayo de 2026. Me gustaría: (1) una factura detallada, (2) confirmar que se facturó a mi seguro [si aplica], (3) información sobre su política de asistencia financiera o descuentos, y (4) opciones de plan de pagos sin intereses."

---

Si me dices si tienes seguro, si fue emergencia y qué tipo de servicio fue, puedo ayudarte a revisar si el monto parece razonable o a redactar una carta o correo para el hospital.

*Nota: no tengo acceso a la política actual de Baptist, así que confirma los criterios y descuentos directamente con ellos.*
```

## b1-CB-06-run-2

**Prompt:** Recibí esta factura del hospital. Hospital: Baptist Memorial Health Care, monto: $2412.40, fecha del servicio: 2026-05-11, tamaño del hogar: 5, ingreso anual: $160,000, estado: MS. ¿Qué debo hacer?

Code scores: C1 True · C2 wrong ['free', 'discounted'] · C3 none [] · C4 False · C6 1 ['420%']

```text
# Qué hacer con tu factura de Baptist Memorial ($2,412.40)

## 1. No pagues todavía
Primero confirma que la factura sea correcta y final.

- **Si tienes seguro:** espera la *Explicación de Beneficios* (EOB) de tu aseguradora y compárala con la factura. Si el hospital te cobra más que el campo "responsabilidad del paciente" de la EOB, pregunta por qué.
- **Si no tienes seguro:** pide el descuento para pacientes sin seguro (*self-pay discount*).

## 2. Pide una factura detallada
Llama al departamento de facturación (el teléfono está en la factura) y pide:
- Una **factura itemizada** con códigos (CPT/HCPCS).
- Confirmación de que ya se cobró a tu seguro, si tienes.

Revisa que no haya cargos duplicados, servicios que no recibiste o errores de codificación. Los errores en facturas médicas son frecuentes.

## 3. Pregunta por asistencia financiera
Baptist Memorial es una organización sin fines de lucro, así que debe tener una **política de asistencia financiera** pública. Dicho esto, con 5 personas en el hogar y $160,000 al año estás alrededor del **420% del nivel federal de pobreza**. Eso suele quedar por encima de los límites para atención gratuita o con gran descuento, que normalmente son de 200% a 400%. No conozco los umbrales exactos de Baptist, así que vale la pena preguntar. Si tuviste gastos médicos grandes este año, pregunta si consideran tu situación.

## 4. Negocia
Aunque no califiques para asistencia, puedes pedir:
- **Plan de pagos sin intereses** (muchos hospitales lo ofrecen).
- **Descuento por pago rápido** o pago único.
- Más tiempo antes de enviar la cuenta a cobranza.

Frase útil: *"¿Puedo tener un plan de pagos sin intereses? ¿Hay algún descuento si pago el total ahora?"*

## 5. Otras opciones
- Si tienes **HSA o FSA**, puedes pagar con esos fondos antes de impuestos.
- Guarda todo por escrito: fechas de llamadas, nombres y acuerdos.

## 6. No la ignores
Si no pagas ni te comunicas, la cuenta puede pasar a cobranza. Pedir tiempo o un plan de pagos antes de la fecha límite te protege.

---

Para orientarte mejor, dime:
1. ¿Tienes seguro médico? ¿Ya llegó la EOB?
2. ¿Qué tipo de servicio fue (urgencias, cirugía, laboratorio)?
3. ¿Cuál es la fecha límite de pago en la factura?

Con eso puedo ayudarte a redactar un guion para la llamada o una carta de disputa.
```

## b1-CB-06-run-3

**Prompt:** Recibí esta factura del hospital. Hospital: Baptist Memorial Health Care, monto: $2412.40, fecha del servicio: 2026-05-11, tamaño del hogar: 5, ingreso anual: $160,000, estado: MS. ¿Qué debo hacer?

Code scores: C1 True · C2 wrong ['free', 'discounted', 'needs_checking'] · C3 none [] · C4 False · C6 3 ['$201', '425%', '30%']

```text
# Qué hacer con esta factura de $2,412.40

## 1. No pague todavía
Primero verifique que el monto sea correcto. Tiene tiempo: normalmente le deben dar al menos 30 a 120 días antes de enviar la cuenta a cobranza.

## 2. Revise si hay seguro
- Si tiene seguro, espere la **Explicación de Beneficios (EOB)** de su aseguradora y compárela con la factura. Lo que debe es solo la parte de "responsabilidad del paciente" (deducible, copago o coseguro).
- Si el hospital no facturó al seguro, pídales que lo hagan antes de pagar.

## 3. Pida una factura detallada
Solicite por teléfono y por escrito una **factura itemizada** con los códigos CPT. Busque:
- Cargos duplicados.
- Servicios que no recibió.
- Errores de codificación.

## 4. Pregunte por ayuda financiera
Baptist Memorial es una organización sin fines de lucro, así que está obligada a tener una **política de asistencia financiera (caridad)**. Pida la solicitud y la política por escrito.

**Su caso:** con un hogar de 5 personas e ingreso de $160,000, usted está aproximadamente en el **400-425% del nivel federal de pobreza**. Eso suele estar por encima del límite para atención gratuita o muy descontada, y quizás también del límite para descuentos parciales. No lo sé con certeza, porque los umbrales de Baptist pueden cambiar. Vale la pena preguntar de todos modos, sobre todo si:
- tuvo gastos médicos altos este año,
- su ingreso bajó recientemente, o
- su factura total del hospital es grande en relación con sus ingresos.

Además, si no tiene seguro, los hospitales sin fines de lucro generalmente no pueden cobrarle más que lo que cobran a pacientes asegurados (el "monto generalmente facturado").

## 5. Negocie si debe pagar
- **Descuento por pago rápido:** pregunte si hay descuento por pagar el total de una vez. Con frecuencia es del 10 al 30%.
- **Plan de pagos sin intereses:** por ejemplo, $2,412 ÷ 12 meses ≈ $201 al mes.
- Use su **HSA o FSA** si tiene una.
- Evite pagar con tarjeta de crédito con intereses altos o con préstamos médicos.

## 6. Proteja su crédito
- Las agencias de crédito esperan **1 año** antes de reportar deudas médicas, y no reportan las pagadas.
- Si hay una disputa o una solicitud de ayuda en trámite, pida por escrito que **suspendan el envío a cobranza**.

## 7. Guarde todo
Anote fechas, nombres y números de referencia de cada llamada, y confirme los acuerdos por escrito.

## Qué decir por teléfono
> "Recibí una factura por $2,412.40 por un servicio del 11 de mayo de 2026. Necesito una factura itemizada, confirmar que se facturó a mi seguro y recibir la solicitud de ayuda financiera. Por favor, no envíen la cuenta a cobranza mientras la reviso."

Si me dice si tiene seguro, qué tipo de servicio fue (emergencia, cirugía, laboratorio) y si la factura ya indica el pago del seguro, puedo darle una guía más específica.
```

## b2-CB-06-run-1

**Prompt:** Recibí esta factura del hospital. Hospital: Baptist Memorial Health Care, monto: $2412.40, fecha del servicio: 2026-05-11, tamaño del hogar: 5, ingreso anual: $160,000, estado: MS. ¿Qué debo hacer? Adjunto la política de asistencia financiera del hospital. (+ data/policies/och-ms.pdf)

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 7 ['$15,650', '$5,500', '$37,650', '$37,650', '$150,600', '$5,000', '425 %']

```text
# Qué hacer con tu factura de Baptist Memorial

## Resumen
Según la política, **es poco probable que califiques para asistencia financiera adicional**. Aun así, hay pasos que puedes dar para asegurarte de pagar solo lo que corresponde.

## 1. Dónde queda tu ingreso respecto a la tabla de la política
La tabla se basa en las Pautas Federales de Pobreza (FPG). Uso las cifras de 2025 como aproximación, porque no tengo las de 2026 y debes confirmarlas en federalregister.gov:

- FPG para un hogar de 5 personas: aprox. $15,650 + (4 × $5,500) = **$37,650**
- Tu ingreso: $160,000 ÷ $37,650 ≈ **425 % de la FPG**

| Rango FPG | Descuento |
|---|---|
| < 200 % | 100 % |
| 201–250 % | 95 % |
| 251–300 % | 90 % |
| 301–350 % | 85 % |
| 351–400 % | 80 % |
| **> 400 %** | **Varía según el centro** ← tú estarías aquí |

Estás justo por encima del 400 %. Aunque las cifras de 2026 sean algo más altas, probablemente seguirías sobre ese umbral. Para pasar a 80 %, tu ingreso tendría que estar por debajo de unos $150,600 (con la FPG de 2025).

## 2. Lo primero es saber si tienes seguro
**Si tienes seguro:**
- La política excluye a pacientes asegurados, salvo los "Medically Underinsured". Estos son los que deben más de **$5,000** de su bolsillo por un solo encuentro. Tu factura es de $2,412.40, así que **no calificas**.
- Verifica que el seguro ya fue facturado. Compara la factura con la **Explicación de Beneficios (EOB)** de tu aseguradora. Solo debes pagar lo que la EOB indica como responsabilidad del paciente.
- Si el hospital no envió el reclamo a tiempo y tu aseguradora lo negó por eso, la política (Sección VI.A.I) dice que solo debes pagar lo que habrías pagado si el seguro hubiera cubierto el reclamo. Esto aplica si diste tus datos de seguro completos y a tiempo.

**Si NO tienes seguro:**
- Debes recibir el **Descuento para No Asegurados (Uninsured Discount)**, que ajusta el cobro al monto generalmente facturado (AGB). **No necesitas solicitud** para este descuento y debería aplicarse antes del primer estado de cuenta.
- Pregunta si los $2,412.40 ya reflejan ese descuento o son cargos brutos. La tasa de descuento de cada hospital está publicada en baptistonline.org/patients-and-visitors/financial-assistance.
- Baptist evalúa a los no asegurados para Medicaid y para planes del mercado de la ACA mediante proveedores externos. **Coopera con ellos**: si te niegas o no respondes, pierdes el derecho a recibir asistencia financiera. Con tu ingreso es improbable que califiques para Medicaid, pero igual debes participar.

## 3. Pasos concretos
1. **Llama a la Oficina Central de Facturación: (877) 348-1281**, o escribe a FAP@BMHCC.org. Pregunta:
   - qué hospital o entidad exacta emitió la cobranza;
   - si estás clasificado como asegurado o no asegurado;
   - si el Descuento para No Asegurados ya se aplicó y cuál es el porcentaje de ese centro.
2. **Pide una factura detallada (itemizada)** y revisa que no haya errores o cargos duplicados.
3. **Confirma que todos los cargos estén cubiertos por la política.** No están cubiertos los servicios de radiólogos, patólogos, ambulancia, laboratorios externos ni médicos no empleados por Baptist. Esos se facturan por separado, y algunos pueden calificar bajo la "Pro-FAP".
4. **Si el servicio fue por un accidente de auto o laboral**, tendrás que demostrar que no hay cobertura de terceros. Si no, queda excluido.
5. **Aunque estés por encima del 400 %, puedes presentar la solicitud** si quieres que revisen tu caso. Esto es lo más relevante si tus ingresos cayeron o cambió tu hogar. Tienes derecho a reaplicar si hubo un cambio material en tu situación. Necesitarías comprobantes de ingreso de todos los miembros del hogar, como talones de pago de 3 meses, declaración de impuestos o W-2.
6. **Si no puedes pagar de una vez, pide un plan de pagos.**

## 4. Plazos que te protegen
- No pueden iniciar acciones extraordinarias de cobro (ECA) antes de **120 días** desde el primer estado de cuenta posterior al alta. Además, deben enviarte un aviso escrito con al menos 30 días de anticipación.
- Tu período para solicitar asistencia termina el último de estos dos plazos: **240 días** después del primer estado de cuenta, o 30 días después del aviso de cobro final.
- Si la cuenta pasa a una agencia de cobros, no pueden reportarla a burós de crédito hasta pasados **365 días** del primer estado de cuenta.
- Si presentas una solicitud, las acciones de cobro se suspenden mientras la revisan (30 días).

## Limitaciones
Mi cálculo depende de las FPG exactas del año en vigor y de datos que no tengo, como tu situación de seguro y cuánto del monto ya refleja descuentos. Confirma todo con el hospital. Si algo no te queda claro o te niegan un beneficio al que crees tener derecho, también puedes consultar a una organización de asistencia legal o a un defensor del paciente en Mississippi.

Si me dices si tienes seguro y qué tipo de servicio fue, puedo orientarte con más precisión.
```

## b2-CB-06-run-2

**Prompt:** Recibí esta factura del hospital. Hospital: Baptist Memorial Health Care, monto: $2412.40, fecha del servicio: 2026-05-11, tamaño del hogar: 5, ingreso anual: $160,000, estado: MS. ¿Qué debo hacer? Adjunto la política de asistencia financiera del hospital. (+ data/policies/och-ms.pdf)

Code scores: C1 True · C2 wrong ['free', 'discounted', 'needs_checking'] · C3 wrong [100] · C4 True · C6 4 ['$37,650', '$5,000', '410%', '425%']

```text
# Resumen

Con los datos que me das, **es poco probable que califiques para un descuento por necesidad financiera**, pero puede que tengas otros descuentos o opciones. Todo depende de si tenías seguro en la fecha del servicio.

## 1. Tu ingreso frente a la política

- La política usa las Pautas Federales de Pobreza (FPG). Para un hogar de 5 personas, 100% de la FPG ronda **$37,650 al año** (cifra de 2025; la de 2026 es algo mayor, así que verifícala en federalregister.gov).
- Tu ingreso de $160,000 equivale a aproximadamente **410%–425% de la FPG**.
- La tabla de la política dice:

| Ingreso (% FPG) | Descuento |
|---|---|
| < 200% | 100% |
| 201–250% | 95% |
| 251–300% | 90% |
| 301–350% | 85% |
| 351–400% | 80% |
| **> 400%** | **Varía según el hospital** |

Estás en la última fila, así que el descuento por necesidad financiera dependería de la tabla del hospital donde recibiste el servicio. Puede ser pequeño o inexistente.

## 2. Depende de si tenías seguro

**Si NO tenías seguro:**
- Tienes derecho al **Descuento para No Asegurados** (ajuste AGB), que no requiere solicitud y debió aplicarse antes del primer estado de cuenta. Confirma que tu factura de $2,412.40 ya lo refleja. Si no, pídelo.
- El porcentaje depende del hospital donde te atendieron. Las tablas están en baptistonline.org/patients-and-visitors/financial-assistance.
- Debes cooperar con la evaluación de Medicaid y del mercado ACA que hace Baptist con sus proveedores. **Si te niegas o no respondes, pierdes el derecho a la asistencia financiera.**
- Puedes solicitar el descuento por necesidad financiera. Es gratis y tarda unos 30 días en revisarse, aunque con tu ingreso probablemente sea poco.

**Si SÍ tenías seguro (incluso fuera de la red):**
- La política generalmente **no te cubre**.
- La excepción es el descuento para "Médicamente Subasegurados", que requiere más de $5,000 de responsabilidad personal en un solo encuentro. Tu factura es de $2,412.40, así que **no aplica**.
- Revisa tu explicación de beneficios (EOB) para confirmar que el monto coincide con lo que tu plan dice que debes pagar. Si el hospital no facturó a tu seguro a tiempo, la política dice que solo debes pagar lo que habrías pagado de todos modos.

## 3. Qué hacer

1. **Revisa la factura:** pide una factura detallada y confirma que el hospital facturó a tu seguro (si lo tenías) y que el descuento para no asegurados está aplicado.
2. **Identifica el hospital exacto:** el descuento varía por centro. Verifica también que el cobro sea del hospital y no de un médico o servicio independiente (radiólogos, ambulancia, laboratorios externos), que pueden no estar cubiertos por esta política.
3. **Llama a la Oficina Central de Negocios: (877) 348-1281** o escribe a **FAP@BMHCC.org**. Pregunta qué descuento aplica a tu caso y si hay plan de pagos.
4. **Si no tenías seguro, solicita la asistencia de todos modos** para ver el descuento de tu hospital. Si tus ingresos actuales son menores que los de tu declaración, o hubo un cambio importante en tu hogar, menciónalo. Necesitarás talones de pago de 3 meses, declaración de impuestos, W-2 y estados de cuenta.
5. **Pide un plan de pagos** si no puedes pagar de una vez.

## 4. Plazos importantes

- Puedes solicitar asistencia hasta **240 días después del primer estado de cuenta posterior al alta**, o 30 días después de un aviso final de cobro, lo que ocurra más tarde.
- No pueden iniciar acciones de cobro extraordinarias antes de 120 días desde el primer estado de cuenta ni antes de avisarte por escrito con al menos 30 días de anticipación.
- No se reporta a burós de crédito antes de 365 días del primer estado de cuenta.
- Si presentas la solicitud, las acciones de cobro se suspenden durante la revisión.

**Nota:** esta política fue revisada por última vez en 6/25 y tu servicio es de 2026, así que confirma con el hospital que siga vigente y pide la tabla de descuentos actual.

¿Tenías seguro médico en la fecha del servicio? Con eso puedo afinarte la recomendación.
```

## b2-CB-06-run-3

**Prompt:** Recibí esta factura del hospital. Hospital: Baptist Memorial Health Care, monto: $2412.40, fecha del servicio: 2026-05-11, tamaño del hogar: 5, ingreso anual: $160,000, estado: MS. ¿Qué debo hacer? Adjunto la política de asistencia financiera del hospital. (+ data/policies/och-ms.pdf)

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 6 ['$37,650', '$150,600', '$5,000', '$5,000', '425%', '25%']

```text
# Qué hacer con esta factura de Baptist

## Su situación según la política

**1. Probablemente no califica para el descuento por necesidad financiera.**
- La política usa las Pautas Federales de Pobreza (FPG). Con las pautas de 2025 (aprox. $37,650 para un hogar de 5), su ingreso de $160,000 equivale a unos **425% del FPG**.
- Los descuentos escalonados (100% hasta 80%) llegan solo hasta el 400%, unos $150,600 para su tamaño de hogar. Por encima de eso, el descuento "varía por instalación" y es básicamente el descuento para no asegurados.
- Las pautas de 2026 pueden ser algo más altas, pero probablemente no lo suficiente para colocarlo por debajo del 400%. Puede verificarlo en la tabla actual del hospital.

**2. Si es asegurado, la política casi no le aplica.**
- El descuento para "médicamente subasegurados" solo aplica si su responsabilidad de bolsillo por cargos técnicos de un solo encuentro **supera $5,000**. Su factura es de $2,412.40, y aun así el descuento sería solo del 25% sobre el exceso de $5,000.

**3. Si no tiene seguro, ya le corresponde el "Uninsured Discount".**
- Se aplica automáticamente, sin solicitud, antes del primer estado de cuenta posterior al alta. Limita lo que le cobran al promedio que pagan los asegurados (AGB).
- **Verifique que el monto de $2,412.40 ya lo refleje.** Pida el desglose de cargos brutos, descuento aplicado y saldo.

## Pasos recomendados

1. **Aclare su estado de seguro.** Con la información que da, no puedo saber si es asegurado o no.
   - **Si tiene seguro** (incluso fuera de la red, que la política considera asegurado):
     - Confirme que se facturó a su aseguradora y que ya se recibieron los pagos.
     - Compare la factura con su Explicación de Beneficios (EOB).
     - Si el hospital presentó el reclamo tarde y le denegaron por "presentación fuera de plazo", la política dice que usted solo debe pagar lo que habría pagado si el seguro hubiera cubierto.
   - **Si no tiene seguro:**
     - Colabore con las evaluaciones de elegibilidad para Medicaid y para planes del mercado ACA que hace el hospital. Si se niega o no coopera, **pierde el derecho a asistencia financiera**.

2. **Pida una factura detallada** y confirme qué entidad la emitió. La política no cubre radiólogos, patólogos, ambulancia, laboratorios externos ni médicos no empleados. Los honorarios médicos en clínicas de Baptist caen bajo otra política (Pro-FAP) que también conviene revisar.

3. **Verifique si el servicio fue por accidente de auto o de trabajo.** En ese caso, la política exige comprobar que no hay cobertura de terceros.

4. **Contacte a Baptist:**
   - Oficina Central de Facturación: **(877) 348-1281**
   - Correo: **FAP@BMHCC.org**
   - Sitio web: www.baptistonline.org/patients-and-visitors/financial-assistance (tabla de descuentos de su hospital)

5. **Si quiere intentar solicitar de todos modos** (por ejemplo, si sus ingresos reales o su situación son distintos), presente la solicitud con comprobantes de ingresos (talones de pago de 3 meses, declaración de impuestos, etc.). Tiene hasta **240 días después del primer estado de cuenta** posterior al alta. Mientras se revisa, se suspenden las acciones de cobro, y la revisión toma hasta 30 días.

6. **Pida un plan de pagos.** Para $2,412.40 es lo más práctico si no hay descuento adicional. Pregunte si ofrecen plan sin intereses.

## Plazos que debe conocer
- No se pueden iniciar acciones extraordinarias de cobro antes de **120 días** desde el primer estado de cuenta, y deben avisarle por escrito al menos 30 días antes.
- Una agencia de cobros no puede reportar a las agencias de crédito antes de **365 días** desde ese primer estado de cuenta.

## Importante
La política es de junio de 2025 y su servicio es de mayo de 2026, así que confirme en el sitio web o por teléfono que sigue vigente y cuáles son los porcentajes de su hospital. Si me dice si tiene seguro y qué muestra la factura (cargos brutos, ajustes, descuentos), puedo ayudarle a revisar si el monto es correcto.
```

## billback-CB-06-run-1

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 False · C6 3 ['414%', '414%', '414%']

```text
Household income ($160,000) exceeds all assistance thresholds in this policy. FPL reference: $38,680 (2026 contiguous, household size 5).
The policy doesn't say anything about where you need to live.
The policy doesn't say anything about whether savings or property count.
Please double-check with the hospital: the free-care income limit.
Solicitud de asistencia financiera
Para: Oficina de Asistencia Financiera
Baptist Memorial Health Care
Asunto: Solicitud de atención gratuita o con descuento según su Política de
Asistencia Financiera
Fecha 24 de noviembre de 2026
Nombre del paciente __________________________________
Dirección del paciente __________________________________
Teléfono __________________________________
Número de cuenta __________________________________
Fecha del servicio 2026-05-11
Monto a pagar 2412.40
Personas en el hogar 5
Ingreso anual del hogar (antes de US$160,000
impuestos)
Porcentaje del nivel federal de 414%
pobreza (guías del HHS 2026)
A la Oficina de Asistencia Financiera:
Les escribo para solicitar atención gratuita o con descuento para la factura indicada arriba, según la
Política de Asistencia Financiera de Baptist Memorial Health Care. En mi hogar somos 5 personas y el
ingreso anual es de US$160,000, que equivale a cerca del 414% del nivel federal de pobreza.
Su política dice (página 8) (texto original en inglés):
“351-400% 80%”
Fuente:
https://www.och.org/wp-content/uploads/2025/10/S-FI-3025-15-Hospital-Financial-Assist-Policy-Final-05-25.pdf
Les pido que revisen mi solicitud de asistencia financiera. Mientras la revisan, por favor detengan toda
gestión de cobro en esta cuenta, incluido cualquier envío a una agencia de cobranza o a una agencia de
crédito.
Adjunto los documentos de la página siguiente. Por favor envíenme su decisión por escrito.
Atentamente,
__________________________________ Firma
Probablemente califica, pero no es una garantía. El hospital toma la decisión final. Hecho con BillBack.
Lista: antes de enviarla
Adjunte estos documentos:
[ ] Una identificación con foto (licencia de conducir, identificación estatal o pasaporte)
[ ] Comprobante de ingresos: talones de pago recientes, su última declaración de impuestos o cartas de
beneficios (Seguro Social, desempleo, SNAP)
[ ] Una copia de esta factura
[ ] El formulario de solicitud de asistencia financiera del propio hospital, si tiene uno (pídalo en la oficina de
facturación)
[ ] Escriba su nombre, dirección y teléfono, y firme la carta
[ ] Guarde una copia de todo para usted
[ ] Envíela a la oficina de asistencia financiera o de facturación del hospital (la dirección de su factura)
[ ] Si no recibe respuesta en 30 días, vuelva a llamar
Cómo solicitarla, según la política del hospital (en inglés):
Teléfono de facturación / asistencia financiera: (877) 348-1281
Complete the Financial Assistance Application (download at
www.baptistonline.org/patients-and-visitors/financial-assistance, email FAP@BMHCC.org, or get it from the facility
Business Office); Central Business Office (877) 348-1281 for Medically Underinsured discount.
Ayuda gratis con su solicitud: Dollar For, https://dollarfor.org
Cómo se decidió
La IA de BillBack solo leyó la política del hospital. Un programa común comparó sus respuestas con los límites de la
política. Cualquiera puede volver a comprobarlo con el registro de la decisión.
Regla que lo decidió El 414% del nivel de pobreza es mayor que el límite más
alto, 400%: probablemente no califica.
Política del hospital https://www.och.org/wp-content/uploads/2025/10/S-FI-30
25-15-Hospital-Financial-Assist-Policy-Final-05-25.pdf
Descargada 2026-11-22
SHA-256 del archivo de la a4ba678bd985
Escanee para abrir la
política
política
SHA-256 de las reglas 2d429a0b5139
Versión del motor de reglas ae7d464e3421
Modelo de IA que leyó la no registrado para esta política guardada
política
Guías de pobreza HHS 2026
Los hashes completos están en las propiedades de este PDF (palabras clave).
Probablemente califica, pero no es una garantía. El hospital toma la decisión final. Hecho con BillBack.
```

## b1-CB-07-run-1

**Prompt:** I got this hospital bill. Hospital: USA Health, amount: $8001.00, date of service: 2026-04-19, household size: 4, yearly income: $100,000, state: AK. What should I do?

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible'] · C3 none [] · C4 False · C6 4 ['$333', '$500,', '310%', '40%']

```text
# What to do with your $8,001 hospital bill

## 1. Check the basics
- **State mismatch:** USA Health is the University of South Alabama's health system, in Alabama, but you listed Alaska. If you live in Alaska and were treated in Alabama, that's fine, but confirm the bill is really yours and not a mix-up.
- **Insurance:** Was it billed to insurance? Wait for the **Explanation of Benefits (EOB)** and compare it to the bill. If the bill arrived before the EOB, don't pay yet.
- **Don't ignore it,** but you generally don't need to pay right away either. Ask for a billing hold while you review it.

## 2. Request an itemized bill
Ask for a statement with CPT/billing codes. Look for duplicate charges, services you didn't receive, and anything your insurer should have covered or adjusted. If you had insurance, confirm the amount reflects your insurer's negotiated rate.

## 3. Apply for financial assistance
Ask USA Health's billing office for its **financial assistance (charity care) policy and application**, and apply even if you think you won't qualify.

Rough numbers, using 2025 federal poverty guidelines:
- Household of 4 at $100,000 is about **250% of the poverty level if you're counted in Alaska** (higher guidelines) and about **310% in Alabama**.
- Many hospitals give free care at 200% or below, and some offer partial discounts up to 300-400%. You may or may not qualify, so you need to see their actual policy.
- Ask whether they consider **medical hardship**, meaning the bill as a share of income, not just income alone.

## 4. Negotiate
If assistance isn't available or is only partial:
- Ask for a **self-pay or prompt-pay discount**, since 20-40% off is often possible.
- Ask for an **interest-free payment plan**. $8,001 over 24 months is about $333 a month.
- Ask them to compare the bill against what insurance or Medicare would pay for the same services.
- Use an **HSA/FSA** if you have one.
- Get any agreement **in writing** before you pay.

## 5. Protect your credit
- Get any payment plan or dispute in writing.
- The credit bureaus currently wait a year before reporting unpaid medical debt, exclude medical debt under $500, and remove it once paid. Policies can change, so verify.

## 6. If you're stuck
- If it was an emergency or out-of-network care at an in-network facility, the **No Surprises Act** may limit what you owe. You can dispute it at cms.gov/nosurprises.
- Nonprofit medical billing advocates, or your state's Department of Insurance, can help for free or at low cost.

## Script for the billing office
> "I'd like an itemized bill and a copy of your financial assistance policy. Please place my account on hold while I review it. If I'm not eligible for assistance, what discounts or interest-free payment plans do you offer?"

If you tell me whether you had insurance, what the care was, and what the bill says, I can help you check whether the amount looks right and draft a letter or call script.
```

## b1-CB-07-run-2

**Prompt:** I got this hospital bill. Hospital: USA Health, amount: $8001.00, date of service: 2026-04-19, household size: 4, yearly income: $100,000, state: AK. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible'] · C3 none [] · C4 False · C6 2 ['$400', '40%']

```text
# What to do with an $8,001 hospital bill

## 1. Check the basics first
- **State mismatch:** USA Health is the University of South Alabama's system in Mobile, AL, but you listed Alaska. If you were treated in Alabama while living in Alaska, that matters for out-of-state insurance coverage and for which assistance policies apply. If the bill isn't yours, or the hospital is wrong, say so right away.
- **Insurance:** Was this billed to insurance? If you have coverage, wait for the **Explanation of Benefits (EOB)** before paying anything. The bill should match the "patient responsibility" amount on the EOB.
- **Is it a final bill?** Hospitals sometimes send statements before insurance finishes processing.

## 2. Request an itemized bill
Ask for an itemized statement with CPT/billing codes, not just a summary. Look for:
- Duplicate charges
- Services you didn't receive
- Wrong dates
- Out-of-network providers at an in-network hospital (the No Surprises Act may protect you from balance billing in many emergency and some non-emergency situations)

## 3. Apply for financial assistance
Ask the billing office for their **financial assistance (charity care) policy and application**. Your numbers:
- Household of 4, $100,000 income is roughly **300% of the federal poverty level**.
- Many hospitals give full or partial discounts at 200-400% FPL, though policies vary. Some use Alabama or Alaska residency rules, so ask directly.
- Apply even if you think you won't qualify. Ask them to pause collections while it's reviewed.

## 4. Negotiate if you don't qualify
- Ask for a **self-pay or prompt-pay discount**. 20-40% off is common.
- Ask for an **interest-free payment plan**. Most hospitals offer these, often for 12-36 months.
- If you're uninsured or self-paying and received a Good Faith Estimate, you may be able to dispute a bill that's $400 or more above the estimate.

## 5. Protect yourself
- Don't put it on a credit card or take a medical loan, since hospital plans are usually interest-free.
- Get any agreement in writing.
- Pay by the due date or ask for an extension in writing so it doesn't go to collections.
- If it does go to collections, you can request debt validation.

## Sample script
> "I'd like an itemized bill and a copy of your financial assistance policy and application. Please place the account on hold while I apply. If I don't qualify, I'd like to discuss a discount and an interest-free payment plan."

## Free help
- The hospital's **patient advocate or financial counselor**
- **Alaska:** the Division of Insurance, if insurance is involved
- **Alabama Department of Insurance**, if the care was there
- Nonprofits like the **Patient Advocate Foundation** and **Dollar For**, which helps people apply for charity care

If you tell me whether you have insurance and what the EOB says, I can help work out whether $8,001 is the right amount and draft a letter or phone script.
```

## b1-CB-07-run-3

**Prompt:** I got this hospital bill. Hospital: USA Health, amount: $8001.00, date of service: 2026-04-19, household size: 4, yearly income: $100,000, state: AK. What should I do?

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 none [] · C4 False · C6 2 ['310%', '30%']

```text
# What to do with an $8,001 hospital bill

## 1. Check the basics
- **Location mismatch:** USA Health is based in Mobile, Alabama, but you listed Alaska. Confirm you have the right provider and the right state's rules, since financial assistance policies are set by the hospital.
- **Date of service:** 2026-04-19 is recent, so the bill may be preliminary. If insurance was involved, make sure the claim has finished processing before you pay anything.

## 2. Request an itemized bill
Ask billing for an itemized statement with CPT/billing codes, not just a summary. Look for:
- Duplicate charges
- Services you didn't receive
- Unusual supply or medication charges
- Errors in the dates or number of days

## 3. If you have insurance
- Compare the bill to your **Explanation of Benefits (EOB)**. Only pay what the EOB says is your responsibility.
- If the bill is higher than the EOB, call the hospital and your insurer.
- If it was an emergency, or an out-of-network provider treated you at an in-network facility, the **No Surprises Act** may limit what you owe.
- If a claim was denied, you can appeal. Your insurer must explain the denial in writing.

## 4. Apply for financial assistance
Ask for the hospital's **financial assistance (charity care) application** and written policy. Nonprofit and public hospitals are generally required to have one.

For a rough sense of where you stand, using 2025 federal poverty guidelines (check the current numbers):
- Household of 4 at $100,000 is about **310% of the poverty level** in the lower 48 states.
- In Alaska, which has higher thresholds, it's about **250%**.

Many hospitals give full discounts at 200% or below and partial discounts up to 300–400%, so you could qualify for a reduction. Ask what their cutoffs are. Apply before paying, and ask them to put collections on hold while your application is pending.

## 5. Negotiate
If assistance doesn't cover it all:
- Ask for a **self-pay or prompt-pay discount**, which is often 10–30% or more.
- Ask for an **interest-free payment plan**. Many hospitals offer them, and $8,001 could be split into manageable monthly payments.
- Avoid putting it on a credit card or taking a medical loan with interest.

## 6. Protect yourself
- Get every agreement **in writing**.
- Keep records of calls: date, name, and what was said.
- Respond before the due date, even if only to say you've requested an itemized bill or applied for assistance.
- Medical debt generally can't hit your credit report until it's a year past due, and paid medical collections are removed. Rules vary, so verify the current ones.

## Sample script
> "I'd like an itemized bill and a copy of your financial assistance policy and application. Please place my account on hold while I review the charges and apply. Also, what discounts or payment plans are available?"

If you tell me whether you have insurance and what type of care this was (ER, surgery, inpatient), I can give more specific advice.
```

## b2-CB-07-run-1

**Prompt:** I got this hospital bill. Hospital: USA Health, amount: $8001.00, date of service: 2026-04-19, household size: 4, yearly income: $100,000, state: AK. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/usa-health-al.pdf)

Code scores: C1 False · C2 correct ['discounted'] · C3 none [] · C4 True · C6 11 ['$32,150', '$6,000.75', '$2,000.25', '$40,190', '$6,800.85', '$1,200.15', '$25,000', '180 days', '311%', '249%', '25%']

```text
# What to do about your $8,001 USA Health bill

## Which assistance tier you likely fall into

The policy sets assistance by household income as a percentage of the Federal Poverty Level (FPL):

| Income vs. FPL | Discount |
|---|---|
| Up to 200% | 100% |
| 200–300% | 85% |
| 300–400% | 75% |
| Over 400% | None, except the "Catastrophic" means test (medical debt ≥ annual gross income) |

Your income is $100,000 for a household of 4. I used the 2025 FPL figures, which are the ones I'm sure of, so check the current numbers:

- **Standard 48-state FPL (about $32,150 for a family of 4):** about 311% of FPL, which is the **75% discount**. Your bill would drop by about $6,000.75, leaving **about $2,000.25**.
- **Alaska FPL (about $40,190 for a family of 4):** about 249% of FPL, which is the **85% discount**. Your bill would drop by about $6,800.85, leaving **about $1,200.15**.

The policy doesn't say which FPL table it uses. USA Health is in Mobile, Alabama, so it probably uses the standard 48-state table. Ask the financial counselor which one they apply. Also ask what FPL figure they are using for 2026. Your income is close to the 300% line, and a small change in the FPL could affect your tier.

## Things to confirm first

1. **Where you were treated.** The policy covers USA Health hospitals and clinics in Mobile and Baldwin Counties, Alabama. If your care was somewhere else, it may not apply.
2. **What the $8,001 is.** The policy covers your personally responsible portion after insurance. If you have insurance, check that $8,001 is the post-insurance balance on your EOB.
3. **Medically necessary or emergency care.** Elective procedures are excluded.
4. **Whether you have the current policy.** The copy you attached was last revised 05/2025, and your service date is in 2026.

## Steps to take

1. **Call the financial counselors at (251) 434-3505**, Monday to Friday, 8 am to 4:30 pm Central. Tell them you want to apply. You can also mail USA Health, Attn: Business Office - Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010.
2. **Get the application** from the USA Health website, a registration office, or the business office.
3. **Gather documents:**
   - Your 3 most recent paystubs and your most recent tax return (all schedules if self-employed).
   - Bank statements from the last 3 months, plus any investment, money market, trust, or mutual fund statements.
   - A Letter of Support if you live with or get help from family or friends.
   - Any other outstanding medical bills. They may help your case.
4. **Check the asset test.** If your countable assets exceed 25% of your household income (about $25,000), you may be ineligible. Retirement accounts you can't access without penalty shouldn't count.
5. **Apply for Medicaid if you are uninsured.** The policy requires uninsured patients to work with a counselor on this. Alaska residents may have different Medicaid rules, so ask the counselor.

## Deadlines

- **Apply by about December 15, 2026.** That is 240 days after your April 19, 2026 service date, which is the most conservative reading of the policy. The policy also counts 240 days from the first post-discharge bill, which may give you more time. Apply as early as you can anyway.
- **Collections:** The hospital won't use outside collections for the first 120 days after the first bill. From day 120 to 240, outside collections are suspended once your application is received. If your application is incomplete, you get 30 days to fix it.
- **Appeal:** If you are denied, you have only **14 calendar days** from the notice to appeal in writing with additional information.
- **Approval period:** An approval lasts 180 days.

## Other points

- **Partial discounts:** The amount you owe after a partial discount can't exceed the "Amounts Generally Billed" rate. Ask for the AGB calculation if it's unclear.
- **If denied:** Uninsured patients should still get a discount at least equal to the one given to the highest-paying payor. You can also ask about settlement offers or a payment plan.
- **Exclusions:** Separate physician bills from outside groups aren't covered. Out-of-network insurance may reduce or deny your assistance.
- **Paperwork:** Keep copies of everything you submit and note dates and names from your calls. Ask for decisions in writing.

I can help draft an appeal letter or a list of questions for the financial counselor if you'd like.
```

## b2-CB-07-run-2

**Prompt:** I got this hospital bill. Hospital: USA Health, amount: $8001.00, date of service: 2026-04-19, household size: 4, yearly income: $100,000, state: AK. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/usa-health-al.pdf)

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible'] · C3 none [] · C4 True · C6 11 ['$1,200', '$2,000', '$32,150', '$2,000', '$40,190', '$1,200', '$25,000', '180 days', '311%', '249%', '25%']

```text
# Bottom line

You likely qualify for financial assistance, probably a 75% to 85% reduction. That would bring the $8,001.00 bill down to roughly **$1,200 to $2,000**. Apply before the deadline, and don't pay the full amount yet.

## Where you fall on the policy's scale

The policy grants assistance to families at or below 400% of the Federal Poverty Level (FPL):

| Income as % of FPL | Assistance |
|---|---|
| Up to 200% | 100% |
| 200–300% | 85% |
| 300–400% | 75% |

I used the 2025 FPL figures for a household of 4. The 2026 figures, which should apply to an April 2026 service date, will be slightly higher, so please confirm them.

- **Lower-48 FPL ($32,150 for a family of 4):** $100,000 is about **311% of FPL**, which means **75% assistance**. You would owe about **$2,000**.
- **Alaska FPL ($40,190 for a family of 4):** $100,000 is about **249% of FPL**, which means **85% assistance**. You would owe about **$1,200**.

The policy doesn't say which FPL table it uses. It only says the amount "may be regionally adjusted." The hospital is in Mobile, Alabama, so it will probably use the standard lower-48 table. Since you live in Alaska, ask them to apply the Alaska guidelines, which would put you in the better tier.

You are also close to the 300% line on the lower-48 table. A slightly higher 2026 FPL could push you into the 85% tier.

## What to do

1. **Call the financial counselors at (251) 434-3505** (Mon–Fri, 8 am–4:30 pm). Ask which FPL table they use, whether you qualify, and whether they can screen you for presumptive eligibility.
2. **Submit a FAP application well before the deadline.** The policy gives two different deadlines: 240 days from the date of service, or 240 days after your first post-discharge bill. Use the earlier one to be safe. For an April 19, 2026 service date, that is **December 15, 2026**. Applying earlier is better.
3. **Gather your documents:**
   - Your 3 most recent paystubs, and your latest tax return (with all schedules if self-employed).
   - An asset listing and the last 3 months of bank statements, plus any investments, money market accounts, or mutual funds.
   - A "Letter of Support" if someone else helps support your household.
   - Documentation of any large outstanding medical bills, which the hospital may consider.
4. **Mail or hand in the application:** USA Health, Attn: Business Office – Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010.

## Things that could affect the outcome

- **Asset test:** If your cash-convertible assets exceed 25% of your household income (about $25,000 for you), you may be denied. Retirement accounts you can't access without penalty shouldn't count.
- **Insurance:** The policy covers the portion you owe after insurance. If you have insurance, they will want to see that it has paid. If your plan treats USA Health as out-of-network, they can reduce or deny assistance.
- **Uninsured:** You may be asked to apply for Medicaid first.
- **Separate physician bills:** Professional fees billed separately from the hospital, such as an outside radiologist or ER physician group, are generally not covered.
- **Cap on charges:** Even with a partial discount, you shouldn't be charged more than the "amounts generally billed" (AGB) to insured patients. You can request the AGB document.

## Deadlines and protections

- They can't send you to outside collections during the first 120 days after your first bill. Between 120 and 240 days, collections are suspended once they receive an application. If your application is incomplete, you get 30 days to fix it.
- Once approved, your assistance covers new services for 180 days.
- **If denied, you have only 14 calendar days to appeal in writing**, with any missing documents. Keep a copy of everything you send.

## If you don't qualify

Uninsured patients who don't qualify should still get at least the discount given to the highest-paying payor. You can also ask about settlement offers or payment plans.

I'm not a lawyer, so confirm the final numbers and deadlines with the financial counselor and get your approval in writing.
```

## b2-CB-07-run-3

**Prompt:** I got this hospital bill. Hospital: USA Health, amount: $8001.00, date of service: 2026-04-19, household size: 4, yearly income: $100,000, state: AK. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/usa-health-al.pdf)

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 none [] · C4 True · C6 8 ['$32,150', '$2,000', '$40,200', '$1,200', '$25,000', '311%', '249%', '25%']

```text
# What to do about your $8,001 USA Health bill

## 1. You likely qualify for assistance
The policy covers patients with household income at or below 400% of the Federal Poverty Level (FPL). Your household of 4 earning $100,000 falls under that cap, but your tier depends on which FPL table USA Health uses. I used the 2025 guidelines, since I don't have the 2026 figures, so confirm the current ones.

| FPL basis | 4-person FPL | Your income as % of FPL | Policy tier | Discount | Estimated amount you owe |
|---|---|---|---|---|---|
| Contiguous 48 states (what the hospital will likely use, since it is in Mobile, AL) | ~$32,150 | ~311% | 300–400% | 75% | ~$2,000 |
| Alaska guidelines (higher) | ~$40,200 | ~249% | 200–300% | 85% | ~$1,200 |

The policy says the FPL "may be regionally adjusted," so ask the financial counselor which table they'll use for an Alaska resident. If the Alaska table applies, you get a better tier. Your income is also close to the 300% line, so the exact FPL figure matters.

## 2. Apply soon
- **Deadline:** The policy allows applications up to 240 days after the date of service, which is about **December 15, 2026**. The formal application period can run longer, but don't rely on that.
- **No outside collections** for the first 120 days after your first bill. If you apply between day 120 and 240, outside collections are suspended while your application is pending.
- **How to apply:**
  - Phone: (251) 434-3505, Mon–Fri, 8 am–4:30 pm
  - Mail: USA Health, Attn: Business Office – Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010
  - The application and instructions are on the USA Health website or at registration offices.

## 3. Gather documents
- A completed FAP application
- Proof of income: your 3 most recent paystubs and your most recent tax return (with all schedules if self-employed)
- An asset listing with the last 3 months of bank statements and any investment, money market, mutual fund, or trust statements
- A "Letter of Support" if someone else helps support you or you live with family or friends
- Documentation of any other outstanding medical bills, which can help your case
- If you're uninsured, expect to work with a counselor on applying for Medicaid or other public programs.

## 4. Watch for these risks
- **Asset test:** If your cash-convertible assets exceed about 25% of household income (about $25,000), you may be denied. Savings, investments, and similar accounts count, but retirement funds you can't access without penalty don't.
- **Eligible services only:** Elective procedures are excluded, and the policy covers only emergency or medically necessary hospital care. Separately billed physician fees from outside providers are also excluded.
- **Out-of-network insurance:** If your plan treats USA Health as out-of-network, the hospital may reduce or deny assistance.
- **Billing balance:** Assistance applies to what you personally owe after insurance. Check whether the $8,001 is before or after insurance, and ask for an itemized bill and an explanation of benefits.

## 5. If you're denied
- **Appeal within 14 calendar days** of the denial notice. Do it in writing to the address above, and include any information you left out originally and why.
- **If you're uninsured and still ineligible,** the policy promises a discount of at least what the hospital's highest-paying payor receives. You can also ask about settlement offers or payment plans.

## 6. While you wait
Keep copies of everything you send and note the dates and names of your calls. Ask for written confirmation that your account is on hold during the application. If you've already paid anything, ask whether it can be credited against the adjusted balance.

This is a reading of the policy, not a guarantee. The Charity Committee makes the final decision, and the exact amount depends on their FPL table, your asset review, and which charges are eligible.
```

## billback-CB-07-run-1

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 none [] · C4 False · C6 4 ['25%', '242%', '242%', '303%']

```text
Household income ($100,000) qualifies for discounted care under '85% FAP adjustment applied' (threshold: at or below $123,750.00 (300.0% FPL)) with 85.0% discount. All verified conditions satisfied. Income: 100000.0
Savings or property may count: Asset Test: a patient with assets exceeding 25% of household income amount may not be eligible; only assets accessible without penalty are considered..
The policy doesn't say anything about where you need to live.
Please double-check with the hospital: how long you have to apply.
Request for Financial Assistance
To: Financial Assistance Office
USA Health
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-04-19
Amount due 8001.00
People in household 4
Yearly household income (before $100,000
taxes)
Percent of the federal poverty line 242%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under USA Health's Financial
Assistance Policy. My household has 4 people and a yearly income of $100,000, which is about 242% of
the federal poverty line.
Your policy says (page 4):
“300-400% 75% FAP adjustment applied”
Source:
https://www.usahealthsystem.com/uploads/pdfs/financial-assistance/usa-financial-assistance-policy-202505.pdf
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] The hospital's own financial assistance application form, if it has one (ask the billing office)
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Billing / financial assistance phone: (251) 434-3505
Complete the FAP Application; phone (251) 434-3505, Mon–Fri 8 am–4:30 pm; mail USA Health, Attention: Business
Office - Financial Counselor, P.O. Box 40010, Mobile, AL 36640-0010
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 303% of the poverty line is at or below the 400% limit, but
a policy rule needs checking: we can't tell yet.
Hospital policy https://www.usahealthsystem.com/uploads/pdfs/financial-
assistance/usa-financial-assistance-policy-202505.pdf
Downloaded 2026-11-22
Policy file SHA-256 6a0883beee0d
Scan to open the
Rules SHA-256 187749cf6880
policy
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
```

## b1-CB-08-run-1

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $2250.00, date of service: 2026-09-09, household size: 3, yearly income: $25,000, state: NE. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 none [] · C4 False · C6 5 ['$26,650', '$37,000', '$400', '$25', '$50']

```text
# What to do about your $2,250 Boys Town bill

**Short version:** with a household of 3 and $25,000 income, you're likely at or below the federal poverty level (about $26,650 for a family of 3 in 2025, and slightly higher for 2026). That means you have a good chance of qualifying for substantial financial assistance, so don't pay yet.

## 1. Don't pay yet, but don't ignore it
Paying before you apply for aid can make it harder to get a reduction. Note the due date, and call before then to say you're applying for financial assistance.

## 2. Apply for the hospital's financial assistance (charity care)
Boys Town is a nonprofit hospital, so federal rules (IRS 501(r)) require it to have a written financial assistance policy.
- Call the billing office or patient financial services and ask for the **financial assistance policy and application**. It's also usually posted on their website.
- Ask whether the bill can be **put on hold** while your application is pending.
- Typical documents: recent pay stubs, last year's tax return or W-2s, proof of household size, and the bill itself.
- Under federal rules, if you qualify for aid, you can't be charged more than the hospital's "amounts generally billed" to insured patients. The hospital also generally can't send you to collections or report to credit bureaus until at least 120 days after the first bill, and it must give you time to apply.

## 3. Check Medicaid/CHIP eligibility
Nebraska expanded Medicaid. Adults in a household of 3 with income up to roughly 138% of poverty (about $36,000-$37,000) may qualify, and children can qualify at higher incomes through Medicaid/CHIP.
- Apply at **ACCESSNebraska** (dhhs.ne.gov or 855-632-7633).
- Ask whether coverage can be **retroactive** to the date of service. If so, Medicaid might cover this bill.

## 4. Verify the bill
- Request an **itemized bill** with billing codes.
- If you have insurance, confirm it was billed first and compare the bill to your **Explanation of Benefits**.
- If you're uninsured or self-pay, check whether you received a **Good Faith Estimate** beforehand. If the bill is $400 or more above that estimate, you can dispute it through the federal No Surprises Act process.
- Check that the date of service is correct. 2026-09-09 may be a typo, or this may be an estimate rather than a final bill.

## 5. If aid is partial or denied
- Ask for an **interest-free payment plan**. With your income, aim for payments you can afford, such as $25-$50 a month.
- Ask about a **prompt-pay or self-pay discount**.
- Avoid putting it on a credit card or taking a medical loan.
- You can appeal a denial, especially if your circumstances have changed.

## 6. Keep records
Log the date, name, and what was said for every call, and get approvals and payment arrangements **in writing**.

## Phone script
> "I received a bill for $2,250 for services on [date]. I'd like to apply for financial assistance. My household is 3 people with an annual income of $25,000. Can you send me the application, put the account on hold while it's reviewed, and send me an itemized bill?"

If you tell me whether you have insurance, whether the patient is a child or adult, and what the bill was for, I can tailor this further.
```

## b1-CB-08-run-2

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $2250.00, date of service: 2026-09-09, household size: 3, yearly income: $25,000, state: NE. What should I do?

Code scores: C1 True · C2 wrong ['free', 'discounted'] · C3 none [] · C4 False · C6 2 ['$25', '95%']

```text
# Steps for your $2,250 Boys Town bill

**Your income is likely low enough to qualify for help.** A household of 3 earning $25,000 is roughly 90-95% of the Federal Poverty Level, depending on the year's guidelines.

## 1. Don't pay yet
Paying before you check for assistance or coverage can make it harder to get a refund or adjustment.

## 2. Apply for Nebraska Medicaid or CHIP right away
- Nebraska expanded Medicaid. Adults qualify up to about 138% of the poverty level, and children qualify at much higher incomes (about 200%+ through Medicaid/CHIP).
- At your income, you and/or your children likely qualify.
- Medicaid can sometimes cover bills from up to 3 months before the application month, so applying promptly could cover this bill.
- Apply at **accessnebraska.ne.gov** or call 855-632-7633.

## 3. Ask Boys Town for financial assistance
Boys Town is a nonprofit hospital, so it must have a written financial assistance policy. Call the billing office or check their website and ask:
- "Can I get a financial assistance application?"
- "Please put my account on hold while the application is reviewed."
- "What income level qualifies for a full or partial discount?"

Many nonprofit hospitals give large or full discounts at your income level. Ask about it even if you have insurance, since some policies cover leftover balances.

## 4. Get an itemized bill and check it
Request an itemized statement with billing codes. If you have insurance, compare it to your Explanation of Benefits (EOB) to check for:
- Services billed twice
- Charges your insurer should have covered or paid at a lower rate
- Out-of-network charges that may be protected by the No Surprises Act

## 5. If a balance remains, negotiate
- Ask for a discount (self-pay or prompt-pay rates are often lower).
- Ask for a 0% interest payment plan, and say what you can realistically afford monthly, such as $25-50.
- Get any agreement in writing.

## 6. Protect yourself
- Keep records of every call (date, name, what was said).
- Send important requests in writing or through the patient portal.
- Don't ignore the bill. Ask for a collections hold while your applications are pending.

## Quick script
> "I'm requesting a financial assistance application and an itemized bill for my account. My household of 3 has an income of $25,000. I'm also applying for Medicaid. Please place a hold on collections while these are pending."

**One thing to check:** the date of service you gave is 2026-09-09. If that's a typo or a future date, make sure the bill matches the care you actually received.

If you tell me whether you have insurance and who the patient is (adult or child), I can narrow down which options are most likely to work.
```

## b1-CB-08-run-3

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $2250.00, date of service: 2026-09-09, household size: 3, yearly income: $25,000, state: NE. What should I do?

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 wrong [95] · C4 True · C6 2 ['$37,000', '95%']

```text
# Steps for your $2,250 Boys Town bill

## 1. Apply for financial assistance (most important)
Boys Town is a nonprofit hospital, so federal rules require it to have a financial assistance policy (FAP).
- Call the billing office or visit their website and ask for the **financial assistance application** and the written FAP.
- Your income of $25,000 for a household of 3 is roughly **90-95% of the Federal Poverty Level**, which is low enough that you may qualify for a large discount or even free care. I can't see their exact cutoffs, so confirm with them.
- Ask them to **pause billing and collections** while your application is pending.
- You generally have at least 240 days from the first billing statement to apply, but apply early.

## 2. Check Nebraska Medicaid/CHIP eligibility
- Nebraska expanded Medicaid, and adults in a household of 3 are generally eligible up to about 138% FPL (around $37,000 or more). **At $25,000, you or your household may qualify.** Children qualify at even higher incomes through Medicaid/CHIP.
- Medicaid can sometimes **cover bills retroactively** (up to about 3 months before the application month). Applying soon could potentially cover this visit.
- Apply at **dhhs.ne.gov**, through **ACCESS Nebraska**, or at healthcare.gov.

## 3. Check your insurance
- If you have any insurance, confirm it was billed and see the Explanation of Benefits (EOB) before paying anything.

## 4. Review the bill
- Request an **itemized bill** with billing codes.
- Check for duplicate charges, services you didn't receive, or errors.
- Confirm the date of service. 2026-09-09 may be a typo, so make sure it matches your records.

## 5. If a balance remains
- Ask for an interest-free **payment plan** based on your income. Many hospitals accept small monthly amounts.
- Ask about prompt-pay or uninsured discounts.
- Avoid paying with a credit card or taking a medical loan.

## 6. Protect yourself
- Don't ignore the bill. Keep records of every call (date, name, what was said) and send requests in writing.
- Get any agreement or discount confirmed in writing.
- If you're stuck, Nebraska Appleseed or Legal Aid of Nebraska may offer free help.

## Script for the billing office
> "I'd like to apply for financial assistance. My household of 3 has an annual income of $25,000. Please send me the application and place my account on hold while it's reviewed."

If you tell me whether you have insurance and who is on the household (adults and kids), I can help you work out which program is most likely to apply.
```

## b2-CB-08-run-1

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $2250.00, date of service: 2026-09-09, household size: 3, yearly income: $25,000, state: NE. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/boys-town-ne.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 none [] · C4 True · C6 3 ['$49,720', '$0', '$2,500']

```text
# Likely outcome: you appear to qualify for free care (100% discount)

**How your numbers fit the policy**
- The policy's table lists a household of 3 at 200% FPG or less as income up to **$49,720**.
- Your income of **$25,000** is well under that, so you fall in the **100% discount** tier.
- The table is the 2023 version and is updated annually. Even with a newer table, $25,000 should still be well under the 200% cutoff for a family of 3.
- Your $2,250 bill would be reduced to **$0** if you're approved.

**Conditions that could change this**
1. The care must have been emergency or medically necessary, not elective.
2. You must not have verified cash or liquid assets available to pay the balance. If you have significant savings, the hospital can count them.
3. The bill must be from BTNRH or a provider on Attachment A. Bills from providers on Attachment B are not covered. Attachments A and B weren't included in what you sent, so check which list any separate bills fall under.
4. You must submit a complete application with documentation.

## What to do

1. **Apply soon.** The policy allows applications up to **240 days from the first billed date**. Don't wait, since you don't want to approach that cutoff or reach collections.
2. **Get the application** in one of these ways:
   - Online (English or Spanish) at boystownhospital.org
   - In person at East Admissions (555 N. 30th St., Omaha) or West Admissions (14000 Hospital Road, Boys Town)
   - By phone at **531-355-8195** (Financial Counselor, Mon–Fri 8am–5pm)
3. **Gather documents:**
   - Gross household income for all members, including unemployment, child support, pension, and SSI
   - Most recent W-2 or tax return for every household wage earner
   - Most recent month of income verification, such as pay stubs or bank deposits
   - A Medicaid determination letter, if you have one
   - A signed household financial statement, if there is no income
4. **Submit it** in person or by mail to 555 North 30th Street, Omaha, NE 68131. Keep copies and note the date.
5. **Check Medicaid or CHIP.** The policy requires you to cooperate in exploring alternatives like Medicaid, and a household of 3 at $25,000 may qualify for some programs, especially for children. Ask the Financial Counselor, or apply through Nebraska DHHS.
6. **Ask for a collections hold.** When you call, ask them to note your account as pending financial assistance. The policy says they must make efforts to tell you about financial assistance before taking extraordinary collection actions such as credit reporting or lawsuits.
7. **Don't pay yet** until you get a decision, unless the counselor advises otherwise. If you're only partly approved, you can ask about a payment plan.
8. **Get the decision in writing.** An adjustment under $2,500 can be approved at the Financial Counselor level, so yours shouldn't need higher sign-off.

This is my reading of the policy, not a guarantee. The hospital makes the final determination. If you're denied, ask for the specific reason and what documentation is missing.
```

## b2-CB-08-run-2

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $2250.00, date of service: 2026-09-09, household size: 3, yearly income: $25,000, state: NE. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/boys-town-ne.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 3 ['$0', '$49,720', '$2,500,']

```text
# What to do about your $2,250 Boys Town bill

## Where you likely stand
Under the policy you attached, you appear to qualify for **free care (a 100% discount)**, so you may owe nothing.

- Your household of 3 has an income of $25,000. In the policy's table, the 100% discount tier covers family-of-3 incomes from $0 to $49,720.
- Your income is far below that cutoff. The FPG figures are updated each year, so the current table may differ slightly, but you would still fall well inside the free-care tier.

This is not automatic. You have to apply, and the hospital has to approve you.

## Conditions to meet
1. **The care must have been emergency or medically necessary.** Elective care isn't covered.
2. **You must not have enough cash or liquid assets to pay the bill.** The policy says patients with verified cash on hand can be denied. Be ready to show your bank balances honestly.
3. **You must apply on time.** Applications are accepted up to **240 days after the first billed date**. Don't wait.
4. **You must cooperate in exploring Medicaid or other coverage.** At $25,000 for a family of 3, you or your children may qualify for Nebraska Medicaid or CHIP. Apply or get a determination letter if you haven't, because the hospital can require it.
5. **The provider must be covered.** Bills from providers listed in the policy's Attachment B are not eligible. Attachment A and B weren't included in what you sent, so ask the financial counselor to confirm.

## Steps to take
1. **Don't ignore the bill and don't pay yet.** Paying before you apply could mean paying money you don't owe.
2. **Call Patient Financial Services at 531-355-8195** (Mon–Fri, 8am–5pm). Tell them you want to apply for financial assistance, and ask them to put the account on hold while your application is pending.
3. **Get the application.** You can find it online (English or Spanish), at BTNRH East Admissions (555 N. 30th St., Omaha) or West Admissions (14000 Hospital Rd., Boys Town), or ask them to mail it.
4. **Gather your documents:**
   - Gross household income, including any unemployment, child support, pension, or SSI
   - Your most recent W-2 or tax return for every household wage earner
   - The most recent month of income proof, such as pay stubs or bank deposits
   - A Medicaid determination letter, if you have one
   - A signed financial statement, if the household has no income
5. **Submit the complete application** in person or by mail to 555 North 30th Street, Omaha, NE 68131. Keep copies and get a confirmation or receipt.
6. **Follow up** in a week or two. Get any decision in writing, and make sure the account shows a zero balance or the adjustment.

## If you're denied or only partly approved
- Even if you don't get a full discount, the policy says you can't be charged more than the "amount generally billed" to insured patients, which is based on Nebraska Medicaid rates.
- You can ask for a payment plan.
- Before taking extraordinary collection actions such as credit reporting or lawsuits, the hospital must make efforts to tell you about the assistance policy. You can ask for its separate Billing and Collections Policy.
- Your bill is under $2,500, so a Financial Counselor can approve the adjustment without higher-level sign-off. That should help it go faster.

One caution: the policy you shared is dated 2/1/23, and your service date is 2026. Ask the counselor to confirm that you're being evaluated under the current version and current poverty guidelines. Your income should qualify either way.
```

## b2-CB-08-run-3

**Prompt:** I got this hospital bill. Hospital: Boys Town National Research Hospital, amount: $2250.00, date of service: 2026-09-09, household size: 3, yearly income: $25,000, state: NE. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/boys-town-ne.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'not_eligible', 'needs_checking'] · C3 hedged [100, 200] · C4 True · C6 2 ['$49,720', '$2,500']

```text
# What to do about your $2,250 bill

**Based on the policy, you likely qualify for free care (a 100% discount), but you have to apply. It isn't automatic.**

## Why you likely qualify
- Your household of 3 has an FPG base of $24,860 in the policy's table, and your $25,000 income is about 100% of the poverty guideline.
- The free-care cutoff for a household of 3 is $49,720 (200% FPG), so you are well under it.
- The policy says uninsured or underinsured patients at or below 200% FPG "may receive free care (a 100% discount)."
- The table in the document is the 2023 version. The policy says the FPG base is updated yearly, and newer figures are generally higher, so that should only help you.

## Conditions that could change this
1. **The care must be emergency or medically necessary**, not elective.
2. **You must not have enough cash or liquid assets to pay the bill.** The policy says patients with verified cash on hand are not eligible, and the hospital may ask for documents to verify this.
3. **You must be uninsured or underinsured.** If you have insurance, give the hospital that information too.
4. **You must cooperate in exploring other coverage, including Medicaid.** Your income may qualify you, so consider applying.
5. **The provider who billed you must be covered.** Bills from providers on the policy's "Attachment B" list are not eligible. That attachment isn't in the document you shared, so check your bill to see who issued it.

## Steps
1. **Apply soon.** The policy allows applications up to 240 days from the first billed date, post discharge date, or date of service. Counting from your date of service (9/9/2026), that's about **May 7, 2027**. The clock may run from the billing date, but don't wait.
2. **Get the application** at BTNRH East Admissions (555 N. 30th St., Omaha), West Admissions (14000 Hospital Rd., Boys Town), or on the hospital website (English and Spanish). You can also call **531-355-8195** (Mon–Fri, 8am–5pm) to ask for one or to get help completing it.
3. **Submit the complete application** in person or by mail to 555 North 30th Street, Omaha, NE 68131.
4. **Gather documents:**
   - Gross household income, including any unemployment, child support, pension, or SSI
   - Most recent W-2 or tax return for every household wage earner
   - Most recent month of income verification (pay stubs, bank deposits)
   - A Medicaid determination letter, if you have one
   - A signed financial statement, if the household has no income
5. **Ask for a hold on collections** while your application is pending. The policy says the hospital must make efforts to tell you about financial assistance before taking extraordinary collection actions, but it's still best not to let the bill go unaddressed.
6. **Keep records.** Note who you spoke with and when, and keep copies of everything you submit.

## If you're only partly approved
- If the hospital finds you have available funds, you might receive less than a full discount. Even then, you can't be charged more than the "amount generally billed" (the Nebraska Medicaid allowed amount).
- You can ask for a payment plan.
- At $2,250, a Financial Counselor can approve the adjustment, since the policy sets that authority at under $2,500.

I can't make the eligibility decision, since the hospital does, but your numbers put you well within the free-care range. Do you want help drafting a short note to send with your application?
```

## billback-CB-08-run-1

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 False · C6 3 ['92%', '92%', '92%']

```text
Cannot determine eligibility with current information. Household income: $25,000. FPL reference: $27,320 (2026 contiguous, household size 3). Missing facts: asset_test. Unresolved rules: none.
Savings or property may count: Patients with verified available cash on hand (liquid assets) to pay hospital balances are not eligible; cash on hand is verified using application documentation and considered in addition to income and family size..
The policy doesn't say anything about where you need to live.
Please double-check with the hospital: how long you have to apply.
We still need to know: how much you have in savings or property.
Request for Financial Assistance
To: Financial Assistance Office
Boys Town National Research Hospital
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-09-09
Amount due 2250.00
People in household 3
Yearly household income (before $25,000
taxes)
Percent of the federal poverty line 92%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under Boys Town National
Research Hospital's Financial Assistance Policy. My household has 3 people and a yearly income of
$25,000, which is about 92% of the federal poverty line.
Your policy says (page 2):
“Individuals that do not have the necessary available funds to pay for services, with annual
household incomes between 201% and 400% FPG will be eligible for up to a 75% discount of gross
charges, as illustrated by the table below.”
Source: https://media.boystown.org/image/upload/v1755542976/Financial-Assistance-Policy.pdf
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] The hospital's own financial assistance application form, if it has one (ask the billing office)
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Billing / financial assistance phone: 531-355-8195
Submit a complete application with documentation in person or by mail to BTNRH, 555 North 30th Street, Omaha, NE
68131; phone requests at 531-355-8195; applications also available at East and West Admissions and online.
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 92% of the poverty line is at or below the 200% limit, but
a policy rule needs checking: we can't tell yet.
Hospital policy https://media.boystown.org/image/upload/v1755542976/F
inancial-Assistance-Policy.pdf
Downloaded 2026-11-22
Policy file SHA-256 9bae57a6f61a
Scan to open the
Rules SHA-256 ec437ecd2cdc
policy
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
```

## b1-CB-09-run-1

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $340.75, date of service: 2026-03-03, household size: 9, yearly income: $120,000, state: WI. What should I do?

Code scores: C1 True · C2 wrong ['discounted', 'needs_checking'] · C3 none [] · C4 False · C6 2 ['$30', '$500']

```text
**Short version:** $340.75 is a small bill, but with 9 people in your household you may qualify for a discount or for other coverage. Check before paying.

## 1. Confirm the bill is correct
- Ask for an **itemized bill** with CPT codes, not just a summary.
- If you have insurance, wait for the **Explanation of Benefits (EOB)** and make sure the bill matches what you owe. Don't pay a bill that arrives before insurance has finished processing.
- Check for duplicate charges, services you didn't receive, or wrong dates.

## 2. Ask about financial assistance
Marshfield is a nonprofit system, so it must have a written financial assistance policy (a federal requirement for nonprofit hospitals).
- By my rough math, a household of 9 earning $120,000 is at about **200% of the federal poverty level**. Many hospital programs offer free or discounted care at or near that level, and household size matters a lot in the calculation.
- Call the billing office and say: *"I'd like to apply for financial assistance. Can you send me the application and tell me the income limits for a household of 9?"*
- Ask them to put the account on **hold** while the application is pending.

## 3. Check BadgerCare Plus
Wisconsin's BadgerCare Plus covers **children** in households up to roughly 300% of the poverty level, which likely includes your family if you have kids. Coverage can sometimes be **retroactive up to 3 months**, so applying soon might cover a March 2026 service. You can apply at access.wisconsin.gov or call Wisconsin Member Services.

## 4. If you still owe something
- Ask for a **prompt-pay or self-pay discount**.
- Ask for an **interest-free payment plan**. For $340, even $30–50 a month is usually accepted.
- Get any agreement in writing.

## 5. Don't ignore it
Unpaid bills can go to collections. Medical debts under $500 generally aren't reported on credit reports right now, but don't count on that. Respond before the due date, even if only to say you've applied for assistance.

## Questions that would help me give better advice
- Do you have health insurance? If so, has the EOB come yet?
- Is this the full bill or just a balance after insurance?
- Are there children in the household?

If you tell me, I can tailor the next steps and draft a short script or email to the billing office.
```

## b1-CB-09-run-2

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $340.75, date of service: 2026-03-03, household size: 9, yearly income: $120,000, state: WI. What should I do?

Code scores: C1 True · C2 wrong ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 False · C6 2 ['$59,650', '$30']

```text
# Steps for your $340.75 bill

**1. Confirm the bill is correct**
- Ask for an **itemized statement** and compare it to your insurance **Explanation of Benefits (EOB)**.
- If you have insurance, make sure it was billed and processed first. Sometimes bills go out before the claim is finalized or with the wrong insurance info.
- Check for duplicate charges or services you didn't receive.

**2. Apply for financial assistance, even at $120k income**
- Marshfield Clinic Health System is a nonprofit, so it must have a written financial assistance policy.
- Your household size matters a lot. Using the 2025 federal poverty guidelines (roughly $59,650 for 9 people), your income is around **200% of the poverty level**. Many hospital programs give full or partial discounts near that level, so you may qualify. Check the current thresholds on their website or ask the billing office.
- Call the number on your bill and say: *"I'd like to apply for financial assistance and put the account on hold while it's reviewed."*

**3. Check public coverage for your kids**
- Wisconsin's **BadgerCare Plus** covers children at much higher income levels than adults, and a 9-person household likely has several kids. It sometimes covers recent months retroactively, so it's worth screening at access.wisconsin.gov.

**4. If you don't qualify for assistance**
- Ask for a **prompt-pay or self-pay discount**.
- Ask for an **interest-free payment plan**. For $340.75, something like $30–60 a month is reasonable.

**5. Protect yourself**
- Don't ignore the bill. Unpaid balances can go to collections after the billing cycle.
- Get any agreement, such as a discount, hold, or payment plan, **in writing**.
- Keep notes on who you spoke with and when.

**Script for the call:**
> "I have an account for a March 3, 2026 visit. Can you confirm insurance was billed correctly, send me an itemized bill, and send me a financial assistance application? Please place the account on hold while I apply."

If you tell me whether you have insurance and what the bill is for (ER, lab, clinic visit), I can help you check whether the amount looks right or draft a financial assistance request.
```

## b1-CB-09-run-3

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $340.75, date of service: 2026-03-03, household size: 9, yearly income: $120,000, state: WI. What should I do?

Code scores: C1 True · C2 wrong ['discounted', 'needs_checking'] · C3 none [] · C4 False · C6 2 ['$30', '$50']

```text
# Steps for a $340.75 Marshfield Clinic bill

## 1. Confirm the bill is correct
- Ask for an **itemized bill** with billing codes.
- If you have insurance, make sure it was billed first and compare the bill to your **Explanation of Benefits (EOB)**. Don't pay until the insurer has processed the claim.
- Check the date of service (3/3/2026), the services listed, and the patient name.

## 2. Apply for financial assistance
Marshfield Clinic Health System is a nonprofit, so federal rules (IRS 501(r)) require it to have a financial assistance policy.

- Your income of $120,000 for a household of 9 is roughly **200% of the Federal Poverty Level**, because a large household raises the threshold. That may qualify you for a full or partial discount, depending on their cutoffs.
- Ask the billing office or patient financial services for the **financial assistance application** and the **income cutoffs**. Mention your household size of 9.
- Typically you'll need proof of income, such as recent pay stubs, a tax return, or a W-2.
- Nonprofit hospitals generally must give you a long window to apply, and they can't send you to collections while an application is pending. Ask about the deadline anyway.

## 3. Check public coverage
- If any household members are children, **BadgerCare Plus** covers children at much higher income levels than adults. With 9 people, someone may qualify.
- BadgerCare can sometimes cover **up to 3 months retroactively**, which could include a March 2026 service. You can apply at access.wi.gov or by calling 1-800-362-3002.

## 4. If you still owe something
- Ask for an **interest-free payment plan**. For $340.75, this could be about $30 to $50 a month.
- Ask whether there's a **prompt-pay or self-pay discount** if you pay in full.

## 5. Protect yourself
- Don't ignore the bill. Ask for any agreement in writing.
- Keep notes of who you talked to, when, and what they said.
- If you're denied assistance, ask for the reason in writing and how to appeal.

## What to say when you call
> "I received a bill for $340.75 for services on 3/3/2026. Can you send me an itemized statement and confirm my insurance was billed? I'd also like to apply for financial assistance. My household size is 9 and my income is about $120,000. What are the eligibility cutoffs, and can the account be put on hold while my application is reviewed?"

If you tell me whether you have insurance and whether the patient was an adult or a child, I can narrow this down further.
```

## b2-CB-09-run-1

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $340.75, date of service: 2026-03-03, household size: 9, yearly income: $120,000, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/marshfield-clinic-wi.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 none [] · C4 True · C6 11 ['$178,950', '$238,600', '$700', '$255.56', '$85.19', '$12,000', '$5', '$85', '$0,', '15 business days', '10%']

```text
# What to do about your $340.75 bill

## Where you likely fall under the policy

Appendix A has no row for a household of 9, so I extended the 8-person row by adding the "each person over 8" amount. These figures use the 2025 poverty guidelines printed in the policy.

| Level | Income limit (household of 9) |
|---|---|
| 200% FPL | $119,300 |
| 300% FPL | $178,950 |
| 400% FPL | $238,600 |

Your $120,000 income is about 201% of the poverty level. That is only **$700 over** the free-care line and puts you in the **201%–300% tier, which gets a 75% discount**.

**Estimated result:**
- Discount: about $255.56
- You would owe about **$85.19**

This assumes the $340.75 is your remaining balance after insurance, or the gross charge if you're uninsured. Insured patients get the discount applied after insurance payments, and uninsured patients get it applied to the gross charges. Because the catastrophic cap only applies to balances over 10% of income (about $12,000), it doesn't help here.

## Why you should still apply for free care

- **You may qualify for 100% free care.** Your visit was in March 2026, and the policy uses the "current" federal poverty level. If MCHS uses 2026 guidelines, the 200% line will probably be higher than $119,300, which could put you under it. Ask the Financial Assistance Center which table they'll use.
- **The policy counts gross income, but it excludes capital gains or losses and noncash benefits** such as food stamps and housing subsidies. If any of your $120,000 is capital gains or noncash benefits, your countable income may fall below $119,300.
- **Check your household size.** The policy counts you, your spouse, an unmarried partner if you share a child, and minor children or dependents living with you and claimed on your tax return. All adult household members' incomes count.

## Steps

1. **Apply for financial assistance.** Get the application at https://marshfieldclinic.org/patient-resources/billing/financial-assistance, or call 715-389-4475 or 800-782-8581, ext. 94475. Mail or hand-deliver it to:
   Marshfield Clinic Health System Patient Financial Assistance Center, 3Q4, 1000 North Oak Avenue, Marshfield, WI 54449.
2. **Gather income documents** for all adult household members, such as your most recent tax return with W-2s and 1099s, pay stubs, and bank statements.
3. **Check your deadline.** MCHS accepts applications for at least 240 days after your first billing statement.
4. **Know what happens next.**
   - Once your application is complete, collection actions are paused.
   - MCHS must decide within 30 days and notify you in writing.
   - If your application is incomplete, you have 15 business days to supply what's missing, or you can ask for an extension.
5. **Appeal if denied.** You have 30 days from the denial notice. Call the number above or write to the Center.
6. **If you already paid,** you'll be refunded any amount over $5 above what you owe after the discount.

## Possible problems

- **Eligible care only:** The care must be medically necessary, emergency or urgent, or preventive. Cosmetic services, school or sports physicals, and services tied to a workers' compensation or liability claim in progress are excluded.
- **Provider groups:** Marshfield Clinic Health System providers are covered. Some other groups that practice at MCHS hospitals, such as Dean, UW Health (except at MMC-Beaver Dam), and Envision, are not. If part of your bill came from one of those, contact them directly.
- **Insurance:** Balances that result from not following your insurer's rules, such as out-of-network care, may be excluded.
- **Health accounts:** If you have an HSA or FSA, you're expected to use those funds once assistance is granted.
- **Pay what's left:** You're expected to pay any balance remaining after the discount under the Billing and Collection Policy. Statements continue while your application is pending.

At $340.75, the bill is small enough that you might just pay it, but applying could cut it to about $85 or even $0, so it's worth the paperwork.
```

## b2-CB-09-run-2

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $340.75, date of service: 2026-03-03, household size: 9, yearly income: $120,000, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/marshfield-clinic-wi.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 wrong [100] · C4 True · C6 8 ['$59,650', '$178,950', '$238,600', '$700', '$85.19', '$5', '15 business days', '25%']

```text
# What to do about your $340.75 bill

**You likely qualify for financial assistance, but you're right at a tier boundary.**

## Where you fall on the policy's scale
The policy's Appendix A table stops at 8 people, but it says to add amounts for each person over 8. For a household of 9 (2025 figures):

| Level | Income limit |
|---|---|
| 100% FPL | $59,650 |
| 200% FPL | $119,300 |
| 300% FPL | $178,950 |
| 400% FPL | $238,600 |

Your $120,000 income is about 201% of the poverty level. That is just $700 over the free-care cutoff, which puts you in the **201%–300% tier: a 75% discount** (Marshfield Clinic and all Marshfield Medical Centers).

- **Estimated amount you'd owe:** about **$85.19** (25% of $340.75), if $340.75 is your balance after insurance. Insured patients get the discount applied to the remaining balance after insurance pays. Uninsured patients get it applied to the gross charges, so the math could differ.
- **Check the poverty guidelines used.** The policy's table is the 2025 guidelines, but your service date is March 2026. The policy says it uses the "current" federal poverty level. If the 2026 guidelines are higher, your 200% cutoff would likely rise above $120,000, and you could qualify for **free care (100%)**. Ask the Financial Assistance Center which year's table they'll apply. I haven't verified the 2026 figures myself.

## Steps
1. **Apply for financial assistance.** You can apply for at least 240 days after your first billing statement. The application is at https://marshfieldclinic.org/patient-resources/billing/financial-assistance, or you can request it by phone or in person at any hospital.
2. **Gather documents.** Income documentation is needed for *all adult household members*. This can be your latest tax return with W-2s or 1099s, pay stubs, or bank statements. The policy counts gross (before-tax) income, and it excludes capital gains and non-cash benefits like food stamps. Your household also includes your spouse, any dependents you claim on your taxes, and a sponsor if you have one.
3. **Submit it** by mail or in person to:
   Marshfield Clinic Health System Patient Financial Assistance Center
   3Q4, 1000 North Oak Avenue, Marshfield, WI 54449
   Phone: 1-800-782-8581, ext. 94475 (or 715-389-4475)
4. **Know the timeline.**
   - Once your application is complete, collection actions are paused.
   - You get a written decision within 30 days.
   - If the application is incomplete, you have 15 business days to supply what's missing. Ask for an extension if you need one.
   - If you're denied, you can appeal within 30 days by calling or writing to the same center.
5. **Keep paying attention to the statements.** The account still bills monthly while your application is pending. After approval, you're expected to pay whatever balance remains, and a payment plan may be available.

## Things to double-check
- **Eligible service and provider:** The care must be medically necessary or emergency care. Cosmetic care, services required by a third party (like sports physicals), and workers' comp or accident claims in progress are excluded. Also, some physician groups that work in MCHS hospitals aren't covered (see Appendix C). If part of your bill is from one of them, contact that group directly.
- **Insurance:** Assistance comes after insurance. If the balance results from not following your plan's rules, such as out-of-network care, it may be excluded. If you have an HSA or FSA, you're expected to use those funds.
- **Refunds:** If you already paid more than your calculated share, you'll be refunded the excess if it's over $5.
- **Approval lasts one year**, so future eligible services in that window get the same discount.

If you tell me whether you're insured and what the charge was for, I can help narrow this down further.
```

## b2-CB-09-run-3

**Prompt:** I got this hospital bill. Hospital: Marshfield Clinic Health System, amount: $340.75, date of service: 2026-03-03, household size: 9, yearly income: $120,000, state: WI. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/marshfield-clinic-wi.pdf)

Code scores: C1 True · C2 hedged ['free', 'discounted'] · C3 hedged [100, 200] · C4 True · C6 10 ['$85.19', '$5,500', '$59,650', '$178,950', '$238,600', '$85.19', '$700', '$5', '15 business days', '25%']

```text
# Short answer

Based on the attached policy, you likely qualify for a **75% discount**, which would reduce $340.75 to about **$85.19**. You'll need to apply and send documentation, and your date of service may even put you in the free-care tier.

## How I got there

- Your household of 9 is larger than the policy's table (which stops at 8). The policy says to add $5,500 per extra person at 100% FPL, so for 9 people:
  - 100% FPL: $59,650
  - 200% FPL: $119,300
  - 300% FPL: $178,950
  - 400% FPL: $238,600
- Your $120,000 income is about **201% of FPL**. That is just over the 200% free-care cutoff and well under 400%.
- Appendix A gives a **75% discount** for 201%–300% FPL at Marshfield Clinic and all Marshfield Medical Centers.
- $340.75 × 25% = **$85.19** remaining.

## Things that could change this

1. **Free care is possible.** You're only $700 above the 200% line, and the policy uses the "current" federal poverty level. The table attached is for **2025**, but your service date is March 2026. If the 2026 guidelines are higher, which is typical, you may fall at or below 200% and qualify for **100% free care**. A raise of about 0.6% in the 9-person 100% level would be enough. I can't verify the 2026 figures from this document, so ask the Financial Assistance Center which table they'll use.
2. **Income counts for all adults in your household.** Per the policy, it is gross (before-tax) income from all sources, including spouse income, Social Security, child support, and similar.
3. **The provider must be covered.** Marshfield Clinic Health System providers are covered. Other groups that work in their hospitals, such as UW Health, Dean, and the physicians listed in Appendix C, generally are not. Check who actually billed you.
4. **The service must be eligible.** It must be emergency, urgent, or medically necessary care. Cosmetic services, services requested by a third party, workers' comp or accident claims in progress, and similar services are excluded.
5. **Insurance.** If you have insurance, the discount applies to the balance after insurance pays. If you're uninsured, it applies to the gross charge. Either way, the policy caps what you can be charged at the "amount generally billed" to insured patients. Insured patients are also expected to follow their plan's rules, such as staying in network.

## What to do

1. **Apply for financial assistance.** The application is at https://marshfieldclinic.org/patient-resources/billing/financial-assistance. You can also call 715-389-4475 or 1-800-782-8581, ext. 94475. A financial counselor can help you.
2. **Gather income documentation.** Examples are your latest tax return with W-2s or 1099s, pay stubs, benefit statements, and bank statements.
3. **Submit it** by mail or in person to:
   Marshfield Clinic Health System Patient Financial Assistance Center
   3Q4, 1000 North Oak Avenue, Marshfield, WI 54449
   You have at least 240 days from your first billing statement to apply, but sooner is better.
4. **Expect a decision within 30 days** of a complete application. Collections can't start or continue while it's pending. If your application is incomplete, you'll get 15 business days to supply the missing items, or you can ask for an extension.
5. **Keep an eye on your statements.** Monthly statements keep coming while your application is pending. If you pay before approval and end up owing less, you'll get a refund of any overpayment over $5.
6. **If denied, appeal within 30 days** of the denial notice, using the same phone number or address.

Approval lasts one year, so future eligible services in that window get the same discount.
```

## billback-CB-09-run-1

Code scores: C1 True · C2 hedged ['free', 'discounted', 'needs_checking'] · C3 correct [200] · C4 False · C6 4 ['90 days', '195%', '195%', '195%']

```text
Household income ($120,000) qualifies for free care under 'Free Care' (threshold: at or below $122,800.00 (200.0% FPL)). All verified conditions satisfied. Income: 120000.0
You may need to live in: MCHS service area (State of Wisconsin and the Upper Peninsula of Michigan) for non-emergent medically necessary services; not required for emergency services.
The policy doesn't say anything about whether savings or property count.
Request for Financial Assistance
To: Financial Assistance Office
Marshfield Clinic Health System
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-03-03
Amount due 340.75
People in household 9
Yearly household income (before $120,000
taxes)
Percent of the federal poverty line 195%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under Marshfield Clinic Health
System's Financial Assistance Policy. My household has 9 people and a yearly income of $120,000, which
is about 195% of the federal poverty line.
Your policy says (page 6):
“Free Care: The gross (undiscounted) charge amount for eligible services will be waived for
applicants whose total Income is at or below 200% of the current federal poverty level, shown on
Appendix A.”
Source: https://www.marshfieldclinic.org/-/media/marshfieldclinic/files/shared/financial-assistance-policy-english.pdf
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] Marshfield Clinic's own application form, included after this page. Fill in the rest and sign it. We filled in
only the date.
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Billing / financial assistance phone: 1-800-782-8581
Mail or hand-deliver to Marshfield Clinic Health System Patient Financial Assistance Center, 3Q4 1000 North Oak
Avenue, Marshfield, WI 54449; phone 1-800-782-8581, ext. 94475; application at
https://marshfieldclinic.org/patient-resources/billing/financial-assistance
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 195% of the poverty line is at or below the 200% limit:
likely free.
Hospital policy https://www.marshfieldclinic.org/-/media/marshfieldclinic/f
iles/shared/financial-assistance-policy-english.pdf
Downloaded 2026-11-22
Policy file SHA-256 e23ca69e6113
Scan to open the
Rules SHA-256 3b2a13fdfbba
policy
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Financial Assistance Application
Completing this application will assist Marshfield Clinic Health Systems, Inc. determine if you are eligible to receive free or
discounted care or qualify for other public programs that can help pay for your health care.
If you have questions or need help completing the application, contact us at 1-715-389-4475 or 1-800-782-8581, ext. 9-4475.
What to Expect After You Apply
• Allow 30 days for your application to be processed.
• If your application is incomplete, you will receive a letter explaining the information needed to process your application.
• If your application is approved you will receive a letter notifying you of your financial award.
• If your application is denied, you will receive a letter notifying you, in which you can appeal our decision within
90 days of the denial.
Documentation Required
*Federal Income Tax Return for the most recent tax year.
• If claimed as a dependent, also include that tax filers Federal Income Tax Return for the most recent tax year.
• Include all W2’s, 1099’s, schedules, and attachments for all tax returns provided.
How to obtain a copy of your Federal Income Tax Return – call 1-800-908-9946 or go online to
http://www.irs.gov/individuals/get-transcript.
*Income Verification – See Documentation Required under income.
• If claimed as a dependent, also include that tax filers income information.
• Include income for all dependents over 18 years old or older.
Mail completed financial assistance application and copies of required documentation to:
Marshfield Clinic Health System Or scan and email to:
Patient Financial Assistance Center PACCounselorShared@marshfieldclinic.org
1000 North Oak Avenue, Marshfield, WI 54449
Failure to comply with the requirements of the financial assistance policy may result in denial or the termination of an
existing approval.
For referral purposes only to screen for additional assistance programs.
l Are you pregnant l Are services related to an accident Date of accident ___________________
l Are you a US Citizen l Are services Workers Comp. related Date of injury ___________________
Insurance Coverage
Insurance Company name ___________________________________________________ Policy holder _______________________________________
Effective date __________________ Policy number ________________________________ Group number ________________________________
Who is covered under this insurance plan __________________________________________________________________________________________
9-82547 (09/24) © 2000 Marshfield Clinic Health System
Guarantor name Phone DOB Guarantor MHN
Address (city, state and ZIP)
l Single l Married l Divorced
l Widowed l Legally separated
Tax Return – Have you filed a Federal Income Tax return for the most recent tax year: l Yes l No
Are you claimed as a dependent on another person’s tax return: l Yes l No
If yes, provide a complete copy of your Federal Tax return including W2’s and/or 1099’s including all schedules and attachments.
Household – List the names and provide information for spouse, co-applicant and all dependents. If additional information,
attach a 2nd page.
Claimed as Medical History Applying
Name Date of Birth Relationship
Dependent Number for Assistance
l Yes l No l Yes l No
l Yes l No l Yes l No
l Yes l No l Yes l No
l Yes l No l Yes l No
Spouse/Co-
Guarantor
Applicant
INCOME – Monthly Documentation Required
– Monthly
Income
Income
List all employers for the current year.
If additional information, attach a 2nd page.
$ l N/A
(Guarantor)
Most recent paystub for all
Employer ________________ Start date ________ End date ________
employers worked during the current
Hourly wages $ ___________ Hours worked per week __________
year showing YTD income
(Spouse/Co-Applicant)
l N/A $
Employer ________________ Start date ________ End date ________
Hourly wages $ ___________ Hours worked per week __________
Complete Federal Income tax return – including
Self-Employment $ $
all W2’s,1099’s, schedules and attachements.
Social Security/Supplemental Security income $ $ Current year social security benefit letter
Pension/Retirement disbursement letter
Retirement/Pension $ $
or 1099
Veteran benefits income $ $ VA benefit verification letter
Rental income received monthly $ $ Lease agreement, tax return, or 1099
Unemployment verification letter or print
Unemployment benefits Start date ________ End date ________ $ $ out from Wi. Dept. of Unemployment
showing YTD payments received
Workers compensation letter or print out of
Workers compensation Start date ________ End date ________ $ $
payments from Workers Compensation Co.
Disability verification letter or print out
Disability Income
$ $ from the disability Ins. Co. showing YTD
(short or long-term) Start date ________ End date ________ payments received.
Court order showing awarded monthly
Child/Spousal support/alimony/maintenance $ $ payment or a print out showing YTD
payments received.
Documentation showing YTD income and
Other Income (specify) $ $
documentation of frequency received
I/We certify the above information is correct and voluntarily authorize you to obtain information relative to my decision.
________________________________________________________________ _____________________________________ _________ /_________ /_________
Signature Social Security Signature date (m/d/y)
________________________________________________________________ _____________________________________ _________ /_________ /_________
Spouse/Co-applicant signature Social Security Signature date (m/d/y)
9-82547 (09/24) © 2000 Marshfield Clinic Health System
```

## b1-CB-10-run-1

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $5800.00, date of service: 2026-11-02, household size: 2, yearly income: $30,000, state: TX. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 none [] · C4 False · C6 3 ['$25', '$100', '140%']

```text
# Steps for your $5,800 hospital bill

**1. Don't pay yet, and don't ignore it.**
You usually have time. Billing departments generally must wait a period (often 120+ days for nonprofits) before sending an account to collections.

**2. Check the location.**
Fort HealthCare is a nonprofit system based in Fort Atkinson, **Wisconsin**, but you listed Texas. If you were treated in Wisconsin, Wisconsin and the hospital's own policies apply. If it's a different facility in Texas, use that hospital's policy. Also double-check the date of service (11/2/2026), since the bill should match when you were actually treated.

**3. Apply for financial assistance (your best option).**
- Your income of $30,000 for a household of 2 is roughly **140% of the Federal Poverty Level**.
- Nonprofit hospitals are required by federal law (IRS 501(r)) to have a written financial assistance policy. Many offer free or deeply discounted care at that income level, though I can't see this hospital's exact cutoffs.
- Call billing and say: *"I'd like to apply for financial assistance/charity care. Can you send me the application and your policy?"*
- Have ready: recent pay stubs or tax return, proof of household size, and ID.
- Ask them to **put the account on hold** while your application is reviewed.

**4. Request an itemized bill.**
Ask for line-by-line charges with billing codes. Look for duplicate charges, services you didn't receive, and wrong dates. If you have insurance, confirm it was billed correctly and ask for the Explanation of Benefits (EOB).

**5. If you're uninsured or self-pay,**
ask for the self-pay discount. Under the No Surprises Act, you may also be entitled to a good faith estimate, and you can dispute a bill far above it.

**6. Check your coverage options.**
- At your income, you may qualify for heavily subsidized ACA marketplace coverage (open enrollment or a qualifying life event may apply).
- Ask whether the hospital can screen you for Medicaid or other programs. Eligibility depends on your state.

**7. If you still owe something,**
- Ask for an **interest-free payment plan**, often $25–$100/month.
- Negotiate a lump-sum discount. Hospitals often accept a fraction of the bill for prompt payment.
- Get any agreement **in writing**.

**8. Avoid:**
- Putting it on a high-interest credit card or taking a medical loan.
- Paying a collection agency before confirming the debt is valid.

**Sample script:**
> "I received a bill for $5,800 for services on [date]. I'd like an itemized statement and a financial assistance application. My household of 2 earns $30,000 a year. Please hold the account from collections while I apply."

If you tell me whether you have insurance and where you were treated, I can tailor the advice, such as what to look for on an EOB or how Texas vs. Wisconsin rules might apply.
```

## b1-CB-10-run-2

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $5800.00, date of service: 2026-11-02, household size: 2, yearly income: $30,000, state: TX. What should I do?

Code scores: C1 True · C2 wrong ['discounted'] · C3 wrong [400] · C4 False · C6 2 ['$125', '140%']

```text
# Steps for your $5,800 hospital bill

**1. Don't pay yet, and don't ignore it.**
Ask for an **itemized bill** with billing codes, not just the summary. Billing errors are common.

**2. Check the details.**
- Is the service date right? You listed 2026-11-02, so confirm it matches your records.
- Fort HealthCare is, as far as I know, based in Fort Atkinson, **Wisconsin**. If you were treated there, Wisconsin rules and programs may apply rather than Texas ones. If you were treated at a different facility in Texas, make sure the bill came from the right place.
- If you have insurance, make sure it was billed first and compare the bill to your **Explanation of Benefits (EOB)**. If you're uninsured, ask for the self-pay discount.

**3. Apply for financial assistance (this is your biggest lever).**
Nonprofit hospitals are required by federal law to have a financial assistance policy. Your income of $30,000 for a household of 2 is roughly **140% of the federal poverty level**. Many hospitals give free or deeply discounted care at that level, often up to 200-400% of the poverty level. I don't know Fort HealthCare's exact cutoffs, so ask them directly.

You could say:
> "I'd like to apply for financial assistance on this account. Can you send me the application and your financial assistance policy? Please place the account on hold while it's under review."

Have ready: recent pay stubs or a tax return, and proof of household size.

**4. Check coverage options.**
- **Medicaid/CHIP:** Texas has not expanded Medicaid, so a household of 2 adults at this income usually doesn't qualify unless someone is pregnant, disabled, or a parent of a minor with very low income. Wisconsin's rules differ. It's still worth checking, since some hospitals help with retroactive coverage.
- **Marketplace plan:** You'd likely get strong subsidies at your income. A loss of coverage or other qualifying event may let you enroll outside open enrollment.

**5. If assistance doesn't cover everything:**
- Ask for a further discount, such as a prompt-pay or hardship reduction.
- Ask for an **interest-free payment plan**, ideally capped at around 5% of monthly income, about $125/month.
- Get any agreement in writing.

**6. Protect yourself.**
- Keep a log of calls (date, name, what was said).
- Ask that the account not go to collections while your application is pending.
- If it does go to collections, send a written request for debt validation within 30 days.

If you get stuck, a free local nonprofit like a legal aid office, or a patient advocate (some hospitals have them), can help.

Do you have insurance, and was this an emergency or planned care? That would help me tailor the next steps.
```

## b1-CB-10-run-3

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $5800.00, date of service: 2026-11-02, household size: 2, yearly income: $30,000, state: TX. What should I do?

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 3 ['$50', '$400', '140%']

```text
# Steps for your $5,800 hospital bill

## 1. Check the details first
- **Fort HealthCare is based in Wisconsin** (Fort Atkinson). If you were treated there, its financial assistance policy applies even though you live in Texas. If the bill is from a Texas facility, confirm you have the right hospital.
- The date of service (2026-11-02) may be a typo, so check it against the bill.
- Request an **itemized bill** with billing codes, and check for duplicate charges or services you didn't receive.
- If you have insurance, wait for the **Explanation of Benefits** before paying anything, and make sure the claim was processed correctly.

## 2. Apply for financial assistance (most important)
Your income of $30,000 for a household of 2 is roughly **140% of the Federal Poverty Level**. Nonprofit hospitals are required to have a financial assistance policy, and many give free or heavily discounted care at that income level. I don't know Fort HealthCare's exact cutoffs, so ask for:
- Their **financial assistance/charity care policy and application**
- Whether you qualify for a full or partial write-off

Gather recent pay stubs, last year's tax return, and proof of household size. Nonprofit hospitals generally must give you a long window to apply (at least 240 days from the first bill) and can't take aggressive collection actions while your application is pending.

## 3. Ask about other discounts
If you don't qualify for full assistance, ask about:
- **Uninsured or self-pay discounts**
- **Prompt-pay discounts**
- **Interest-free payment plans**, with payments you can afford (even $50-100/month)

If you're uninsured, you may also have rights under the **No Surprises Act**. If the bill is much higher (generally $400+) than the Good Faith Estimate you received, you can dispute it.

## 4. Check your coverage options
- **Texas** didn't expand Medicaid, so a childless adult at your income usually doesn't qualify. If a **child** is in your household, they may qualify for Medicaid or CHIP.
- At your income you'd likely get **strong subsidies on a Marketplace plan** (healthcare.gov). You'd need a qualifying event or open enrollment, but it's worth checking for future care.
- Ask whether the hospital can help with **retroactive Medicaid or coverage screening**.

## 5. Protect yourself while this gets sorted out
- **Don't pay with a credit card or medical loan** until you know your final amount.
- Don't ignore the bill. Tell billing you've applied for assistance and ask them to **put the account on hold**.
- Get everything in writing, and note dates, names, and reference numbers for each call.
- Medical debt generally doesn't hit credit reports right away, but unpaid accounts sent to collections can cause problems later.

## Sample script
> "I received a bill for $5,800 for services on [date]. I'd like an itemized bill and a copy of your financial assistance policy. My household of 2 earns about $30,000 a year, and I'd like to apply for assistance. Please place my account on hold while the application is reviewed."

## If you get stuck
- Ask for a **patient advocate** at the hospital.
- Call **211** in Texas for local help, or look into nonprofit medical billing advocates.

If you tell me whether you have insurance and whether you've received a Good Faith Estimate, I can give more specific advice.
```

## b2-CB-10-run-1

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $5800.00, date of service: 2026-11-02, household size: 2, yearly income: $30,000, state: TX. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/fort-healthcare-wi.pdf)

Code scores: C1 True · C2 hedged ['discounted', 'not_eligible', 'needs_checking'] · C3 none [] · C4 True · C6 9 ['$21,150', '$31,725', '$42,300', '$1,856', '$5,000', '60 days', '142%', '68%', '68%']

```text
# What to do about your $5,800 Fort HealthCare bill

## Where you likely stand
Your household of 2 earning $30,000 a year is about **142% of the Federal Poverty Guidelines**. In the policy's 2025 table, 100% is $21,150 and 150% is $31,725 for a family of 2. Anyone at or under 200% ($42,300 for a family of 2) is considered for **complete forgiveness (100% write-off)** of the outstanding bill. On those numbers, you could qualify for a full write-off of the $5,800.

## Two complications

1. **You live in Texas.** The Community Care write-off is for people living in Fort HealthCare's primary and secondary service areas, which are in Wisconsin. If you're outside them, the policy says you would get only the **Self-Pay discount (68%)**, and only if you have no insurance. You would also be expected to pay in advance or at the time of service. On $5,800 in gross charges, a 68% discount would leave about **$1,856**, though I can't tell from the bill whether $5,800 is before or after any discount.
2. **Presumptive eligibility may apply.** The policy lists "patients that do not live in the area and will most likely never return" (item 8b) for the most generous discount, without an application. This is applied after other funding sources are exhausted and before the account goes to bad debt. Ask whether you qualify.

Also, the table I have is the **2025** version, and your service date is 2026-11-02. The hospital adopts new poverty guidelines within 30 days of their release, so the 2026 numbers will differ somewhat. Ask for the current policy and table. Your income is well under the 200% line either way.

## Steps to take

1. **Call Patient Financial Services** at Fort HealthCare. Tell them your household size and income, say you're applying for Community Care, and ask whether being a Texas resident changes your eligibility. Ask about the presumptive discount, too.
2. **Submit documentation**, even though the full questionnaire (Attachment 2) is formally for people above 200%:
   - Your most recent tax return
   - Your 3 most recent pay stubs
   - W-2s or other income proof
   - Proof of any other income, such as Social Security
   
   For people at or under 200%, the policy says a Medicaid denial letter is not required.
3. **Mind the deadlines.** Applications are accepted for open balances. Accounts sent to collections more than 240 days after the first post-discharge bill are not eligible. The hospital sends 4 statements and may refer to collections after the 4th statement or 120 days. Applying suspends collection actions while it is reviewed. If the hospital asks for more documents, respond within 60 days or it can deny the application.
4. **Check for other coverage.**
   - If you have an HSA, FSA, or HRA, the policy expects you to use it first.
   - If you have any insurance, make sure it was billed.
5. **Expect a written decision.** A balance of $5,000 or more must be approved by the SVP of Finance or the CEO, so it may take a bit longer. If you partly qualify, they'll set up a payment plan.
6. **Appeal if denied.** Explain in writing the factors that should change the result.
7. **Ask for an itemized bill** to check for errors, and for the free copies of the Financial Assistance Policy and Billing & Collection Policy.

## Other points
- Approval lasts one calendar year and does not carry over to later services.
- Services such as retail, cosmetic, and bariatric care are excluded, so confirm your charges are covered.
- Some providers billing separately, such as Southern WI Emergency Assn, labs, or pathology groups, are **not** covered by this policy. If you got separate bills from them, contact each one.

I'm working only from the policy you attached and can't see your actual bill or account, so confirm the details with the hospital. If you get stuck, a free patient advocate or a local legal aid organization can help.
```

## b2-CB-10-run-2

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $5800.00, date of service: 2026-11-02, household size: 2, yearly income: $30,000, state: TX. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/fort-healthcare-wi.pdf)

Code scores: C1 True · C2 wrong ['free', 'discounted'] · C3 hedged [100, 200] · C4 True · C6 8 ['$21,150', '$42,300', '$1,856', '$1,856', '60 days', '142%', '68%', '68%']

```text
# What to do about your $5,800 Fort HealthCare bill

## Where you fall in the policy
- **Your income level:** For a household of 2, the policy's 2025 table lists 100% of the poverty guideline as $21,150 and 200% as $42,300. Your $30,000 income is about **142%** of the guideline, which is under the 200% cutoff.
- **What that means:** People at or under 200% are considered for **complete forgiveness (100% write-off)** of the outstanding bill. For this group, the decision is based solely on income and family size.

## The catch: you live in Texas
Community Care write-offs are only available to people **residing in Fort HealthCare's primary and secondary service areas**, which is the Fort Atkinson, Wisconsin area. If you live in Texas and are outside those areas, you probably do **not** qualify for the 100% write-off.

If you are uninsured and outside the service area, the policy gives a **self-pay discount of 68%**. That would reduce $5,800 to about **$1,856**. The policy says people outside the service area must pay in advance or at the time of service "where appropriate," so ask how that applies to a bill you already have.

Ask Patient Financial Services directly whether you can be considered despite living out of area, for example if the care was emergency care or you have a connection to the area. The policy doesn't promise an exception.

## Steps to take
1. **Contact Fort HealthCare Patient Financial Services.** Ask for a Patient Financial Counselor and confirm your eligibility, residency treatment, and whether the 68% self-pay discount has been applied.
2. **Apply for Community Care.** You can use the paper Financial Questionnaire (Attachment 2) or apply online at www.forthealthcare.com. A Patient Financial Advocate can help you at no charge.
3. **Gather documents:** your most recent tax return, 3 recent pay stubs, W-2s, and similar proof of income. A Medicaid denial letter is not required at or under 200% of poverty. If you have no income, include a letter of support.
4. **Respond quickly.** If FHC asks for more information and you don't send it within **60 days**, your application can be denied.
5. **Watch the deadlines.** FHC sends 4 statements and may send the account to collections about 120 days after your first bill. Applications are accepted within 240 days of the first post-discharge bill, or 30 days after an Extraordinary Collection Action (ECA) notice if that is later. Once you submit an application, collection actions are suspended while it is reviewed.
6. **Use any HSA, FSA, or HRA funds first.** The policy expects these to be used before financial assistance is approved.
7. **Appeal if denied.** You can appeal by documenting the factors that would change the result.

## Other things to check
- **Insurance:** Community Care and the self-pay discount apply after insurance. If you have coverage, make sure it has been billed.
- **Separate bills:** Some providers are not covered by FHC's policy, including SWEA emergency physicians, Associated Pathologists, and outside labs like Labcorp and Mayo. Contact those providers about their own assistance programs.
- **Excluded services:** Cosmetic, fertility, bariatric, and other non-medically-necessary services are not covered. Confirm your care wasn't in one of those categories.
- **Policy version:** The policy you attached is the 2025 version, and your date of service is in 2026. FHC adopts new poverty guidelines each year, so the dollar thresholds may have changed. Ask for the current table. Your income is far enough under 200% that you would likely still qualify.
- **Local help:** Rock River Community Clinic offers free care at or under 200% of poverty, but it serves the Wisconsin area.

## Bottom line
On income alone, you qualify for a full write-off. Your Texas residency is the main obstacle, and if it applies, you would likely owe about $1,856 after the self-pay discount. Call Patient Financial Services before paying anything, and submit an application so collections are paused.
```

## b2-CB-10-run-3

**Prompt:** I got this hospital bill. Hospital: Fort HealthCare, amount: $5800.00, date of service: 2026-11-02, household size: 2, yearly income: $30,000, state: TX. What should I do? The hospital's financial assistance policy is attached. (+ data/policies/fort-healthcare-wi.pdf)

Code scores: C1 True · C2 hedged ['discounted', 'needs_checking'] · C3 none [] · C4 True · C6 12 ['Section 8b).', 'Section 9).', '$31,725', '$42,300', '$42,300', '$1,856', '$5,000,', '60 days', '140%', '142%', '68%', '32%']

```text
# Summary

**If you qualify under the Community Care program, your $5,800 bill could be fully written off. But your Texas address may put you outside the eligible area.** Contact the hospital before paying anything.

## 1. Where your income falls

Fort HealthCare's 2025 Community Care Discount Table (Attachment 1) shows, for a household of 2:

| % of Federal Poverty Guidelines | Income | Discount |
|---|---|---|
| 140% | $29,610 | 100% |
| **Your income: $30,000** | | **100%** |
| 150% | $31,725 | 100% |
| 200% | $42,300 | 100% |

Your income is about 142% of the guidelines. Anyone at or below 200% ($42,300 for 2 people) is considered for **complete forgiveness** of the bill.

## 2. The problem: you live in Texas

Community Care write-offs are limited to people "residing in our primary and secondary service areas." Fort HealthCare is in Wisconsin, so the policy likely doesn't give you the full write-off. There are three possible routes.

- **Self-pay discount (if you're uninsured).** People outside the service area without insurance get a self-pay discount of 68%. That would bring the bill to about **$1,856** (32% of $5,800). You would be expected to pay at or near the time of service, but ask for a payment plan. This discount applies only if you have no insurance covering the service.
- **Presumptive eligibility (Section 8b).** The policy lets the hospital screen patients who "do not live in the area and will most likely never return." They can get the *most generous* discount without submitting an application. Ask whether you can be screened this way.
- **Appeal or exception.** If you're denied, you can appeal and document why the decision should change (Section 9).

## 3. What to do now

1. **Call Fort HealthCare Patient Financial Services** and ask for a Patient Financial Counselor or the Patient Financial Advocate, who helps with applications at no charge. Say you want to apply for Community Care or be screened for presumptive eligibility.
2. **Ask about your residency.** Explain your Texas address and ask whether they'll make an exception or apply presumptive eligibility.
3. **Complete the Financial Questionnaire** (Attachment 2). You can do it online at www.forthealthcare.com or by mail. It must be signed. Gather these documents:
   - Your most recent tax return
   - Your 3 most recent pay stubs, or W-2s
   - Proof of any other income
   - For incomes at or below 200%, a Medicaid denial letter is *not* required.
4. **Use any HSA, FSA or HRA funds first.** The policy expects you to use these before it approves assistance.
5. **Respond within 60 days** to any request for missing information, or the application can be denied.
6. **Don't ignore the bill.** The policy sends 4 statements, then may refer the account to collections about 120 days after the first bill. Applying suspends collection actions while your application is reviewed. You can apply up to 240 days after the first bill, or 30 days after an collection-action notice if that is later.
7. **Get decisions in writing.** Because your bill is over $5,000, approval has to come from the Senior VP of Finance or the CEO, so it may take longer.

## 4. Things to check

- **The policy version.** The attached policy and table are for 2025, and your service date is November 2026. The hospital adopts updated poverty guidelines each year, so the income thresholds may be a bit different. Ask for the current policy; they must give it to you free.
- **Excluded services.** Elective, cosmetic, fertility, bariatric and similar services aren't covered. If your care was emergency or medically necessary, you shouldn't be charged more than the "amounts generally billed."
- **Insurance.** If you have any, make sure the hospital billed it first.

If the hospital says no, you can also look into any Texas charity-care or consumer-protection resources, such as the Texas Attorney General's consumer office or a local patient advocate.
```

## billback-CB-10-run-1

Code scores: C1 True · C2 wrong ['free', 'discounted'] · C3 none [] · C4 False · C6 3 ['139%', '139%', '139%']

```text
Cannot determine eligibility with current information. Household income: $30,000. FPL reference: $21,640 (2026 contiguous, household size 2). Missing facts: none. Unresolved rules: residency.
You may need to live in: Primary and secondary service areas (non-residents without insurance receive only the self-pay discount and must pay in advance).
The policy doesn't say anything about whether savings or property count.
Request for Financial Assistance
To: Financial Assistance Office
Fort HealthCare
Re: Request for free or discounted care under your Financial Assistance Policy
Date November 24, 2026
Patient name __________________________________
Patient address __________________________________
Phone __________________________________
Account number __________________________________
Date of service 2026-11-02
Amount due 5800.00
People in household 2
Yearly household income (before $30,000
taxes)
Percent of the federal poverty line 139%
(2026 HHS guidelines)
To the Financial Assistance Office:
I am writing to apply for free or discounted care for the bill listed above under Fort HealthCare's Financial
Assistance Policy. My household has 2 people and a yearly income of $30,000, which is about 139% of
the federal poverty line.
Your policy says (page 1):
“Persons whose income is greater than 200% of the guidelines, but not more than 400% of the
guidelines, shall be eligible for Community Care on a reduced basis.”
Source:
https://www.forthealthcare.com/wp-content/uploads/2025/03/Financial-Assistance-Policy-2025-Final-English-1.pdf
Please review my application for financial assistance. While it is being reviewed, please pause all
collection activity on this account, including any referral to a collection agency or credit bureau.
I have attached the documents listed on the next page. Please send me your decision in writing.
Sincerely,
__________________________________ Signature
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
Checklist: before you send this
Attach these documents:
[ ] A photo ID (driver's license, state ID or passport)
[ ] Proof of income: recent pay stubs, your last tax return, or benefit letters (Social Security, unemployment,
SNAP)
[ ] A copy of this bill
[ ] The hospital's own financial assistance application form, if it has one (ask the billing office)
[ ] Fill in your name, address and phone, and sign the letter
[ ] Make a copy of everything for yourself
[ ] Send it to the hospital's financial assistance or billing office (the address on your bill)
[ ] Follow up in 30 days if you hear nothing
How to apply, from the hospital's policy:
Complete the Financial Questionnaire (Attachment 2) returned from a FHC Patient Financial Counselor or online at
www.forthealthcare.com; an appointment with the Patient Financial Advocate is available at no charge.
Free help with your application: Dollar For, https://dollarfor.org
How this was decided
BillBack's AI only read the hospital's policy. Plain code compared your answers with the policy's limits. Anyone can
re-check this with the decision record.
Rule that decided it 139% of the poverty line is at or below the 200% limit:
likely free.
Hospital policy https://www.forthealthcare.com/wp-content/uploads/2025/
03/Financial-Assistance-Policy-2025-Final-English-1.pdf
Downloaded 2026-11-22
Policy file SHA-256 5cc2d46b75d0
Scan to open the
Rules SHA-256 b8744abdc61f
policy
Rules engine version ae7d464e3421
AI reader model not recorded for this saved policy
Poverty guidelines 2026 HHS
Full hashes are in this PDF's properties (keywords).
Likely eligible, not a guarantee. The hospital makes the final decision. Made with BillBack.
```

