# Spec Delta

## MODIFIED Requirements

### Requirement: Texto del inicio de la prueba
Cuando un grupo empiece a una hora distinta de la de su prueba, la web MUST indicarlo en la vista por hora como «Inicio prueba general: <hora de la prueba>».

#### Scenario: Grupo que empieza más tarde
- **WHEN** la prueba empieza a las 16:05 y el grupo a las 16:25
- **THEN** la tarjeta del grupo muestra «Inicio prueba general: 16:05»

#### Scenario: Misma hora
- **WHEN** el grupo empieza a la hora de la prueba
- **THEN** no se muestra «Inicio prueba general»
