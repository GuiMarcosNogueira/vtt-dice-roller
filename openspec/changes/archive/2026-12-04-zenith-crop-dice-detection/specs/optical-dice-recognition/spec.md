# Spec Delta: optical-dice-recognition

## ADDED Requirements

### Requirement: Reconhecimento otimizado para imagens em close-up
O sistema SHALL processar imagens focadas em close-up e recortes de dados, instruindo o modelo de visão a concentrar a análise na face superior perfeitamente visível (zênite) e nos detalhes do número em destaque, sem inferir dados ausentes nas bordas.

#### Scenario: Leitura de imagem recortada com zoom
- **WHEN** uma imagem recortada de alta resolução contendo o dado em primeiro plano é enviada para análise
- **THEN** o sistema SHALL identificar o tipo do dado e o valor numérico da face superior, desconsiderando bordas truncadas ou fundo recortado

#### Scenario: Imagem recortada ilegível
- **WHEN** a imagem enviada em close-up estiver severamente fora de foco ou com reflexo excessivo cobrindo os dígitos
- **THEN** o sistema SHALL retornar HTTP 422 com `detail.code` igual a `no_die_detected` ou `invalid_reading`, orientando nova tentativa

### Requirement: Reconhecimento local com modelo especializado (YOLO / ONNX)
O sistema SHALL suportar a execução de inferência local utilizando rede neural especializada em dados poliédricos (via ONNX Runtime), identificando a classe do dado e a face superior com latência reduzida e sem dependência de serviços externos.

#### Scenario: Execução com provedor local bem-sucedida
- **WHEN** a requisição de reconhecimento especifica o provedor `local_yolo` e envia uma imagem válida
- **THEN** o sistema SHALL processar a imagem localmente via ONNX Runtime e retornar o payload estruturado com `die_type`, `value` e `confidence` acima de 0.0

#### Scenario: Falha ou ausência de detecção no modelo local
- **WHEN** o modelo local não detecta nenhum dado ou a confiança for inferior ao limiar mínimo
- **THEN** o sistema SHALL retornar HTTP 422 com `detail.code` igual a `no_die_detected` quando em modo exclusivamente local

### Requirement: Orquestração híbrida de reconhecimento
O sistema SHALL suportar um modo de execução híbrido onde o modelo local especializado é acionado prioritariamente e, caso o resultado seja inconclusivo ou de baixa confiança, aciona automaticamente o provedor de visão multimodal configurado como fallback transparente.

#### Scenario: Modo híbrido com sucesso local
- **WHEN** uma requisição em modo híbrido é processada e o modelo local atinge confiança superior ao limiar (ex: >= 0.85)
- **THEN** o sistema SHALL retornar imediatamente o resultado do modelo local sem realizar chamadas upstream a serviços de IA pagos

#### Scenario: Modo híbrido com fallback para LLM
- **WHEN** uma requisição em modo híbrido é processada e o modelo local retorna baixa confiança ou não detecta o dado
- **THEN** o sistema SHALL repassar automaticamente a imagem para o serviço de visão multimodal e responder com o resultado do LLM
