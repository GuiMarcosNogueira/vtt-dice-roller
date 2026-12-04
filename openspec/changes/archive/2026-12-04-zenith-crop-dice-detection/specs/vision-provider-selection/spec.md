# Spec Delta: vision-provider-selection

## MODIFIED Requirements

### Requirement: Catálogo fixo de provedores
O sistema SHALL expor um catálogo fixo de provedores de visão contendo `server` (padrão do servidor), `deepseek`, `openrouter`, `local_yolo` (modelo especializado local) e `hybrid` (modo híbrido local com fallback para LLM), cada um com identificador, nome e modelo padrão. O sistema SHALL NOT aceitar URL de provedor informada pelo usuário.

#### Scenario: Listagem de provedores
- **WHEN** um cliente consulta a lista de provedores
- **THEN** o sistema SHALL retornar os provedores suportados com `id`, `name`, `default_model` e um indicador de que o provedor exige chave do usuário (`requires_user_key`), verdadeiro para `deepseek` e `openrouter` e falso para `server`, `local_yolo` e `hybrid`

#### Scenario: Provedor desconhecido
- **WHEN** uma requisição de reconhecimento ou de listagem de modelos informa um `provider` fora do catálogo
- **THEN** o sistema SHALL retornar HTTP 422 com `detail.code` igual a `unknown_provider` e SHALL NOT contatar nenhum serviço externo
