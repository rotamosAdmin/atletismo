# Spec Delta

## ADDED Requirements

### Requirement: Destinatarios en copia oculta
El sistema MUST permitir indicar, para cada club suscrito, direcciones en copia oculta. Estas MUST recibir el mismo correo que las visibles y MUST NOT aparecer en el mensaje que recibe ningún destinatario. Cada club MUST tener al menos una dirección, visible u oculta.

#### Scenario: Direcciones visibles y ocultas
- **WHEN** un club tiene una dirección visible y dos en copia oculta
- **THEN** se envía un único correo que reciben las tres y en el que solo figura la visible

#### Scenario: Todas ocultas
- **WHEN** un club solo tiene direcciones en copia oculta
- **THEN** todas reciben el correo, en «Para» figura la cuenta remitente y ninguna dirección del club aparece en el mensaje

#### Scenario: Dirección repetida
- **WHEN** una dirección está a la vez entre las visibles y las ocultas, aunque difiera en mayúsculas
- **THEN** recibe el correo una vez y no aparece en el mensaje

#### Scenario: Sin copia oculta
- **WHEN** un club solo tiene direcciones visibles, como hasta ahora
- **THEN** el correo se envía con todas en «Para»

#### Scenario: Club sin direcciones
- **WHEN** un club no tiene ninguna dirección visible ni oculta
- **THEN** la ejecución informa de que la configuración de avisos no es válida y no envía avisos, sin afectar a la publicación

#### Scenario: Simulación
- **WHEN** se simulan los avisos de un club con direcciones ocultas
- **THEN** la salida muestra a qué direcciones se enviaría, indicando cuáles van en copia oculta
