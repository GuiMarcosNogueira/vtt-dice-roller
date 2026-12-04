# Proposal

## Why

Atualmente, o reconhecimento óptico de dados enfrenta taxas elevadas de erro e alucinação por parte de modelos de linguagem de visão (LLMs), além de dependência de conexão externa, custos com tokens e latência de rede. Ao mesmo tempo, dados físicos de RPG são objetos poliédricos com geometrias muito específicas (`d4`, `d6`, `d8`, `d10`, `d12`, `d20`, `d100`), onde redes neurais dedicadas de detecção de objetos (como YOLO) superam modelos genéricos em velocidade e assertividade.

A **Trilha Recomendada Completa** une a física da captura à inteligência computacional híbrida:
1. **Guia Zenital e Auto-Crop**: Garante que o dado seja capturado em ângulo perpendicular (75° a 90°) e com zoom focal máximo (Bounding Box isolado).
2. **Motor Local Especializado (YOLO / ONNX Runtime)**: Processa a imagem recortada localmente em ~20ms com alta assertividade e custo zero.
3. **Pipeline Híbrido com Fallback**: Quando o modelo local opera com baixa confiança ou o usuário opta por modelos de linguagem, o sistema despacha o recorte otimizado ao LLM multimodal (Gemini, OpenRouter, DeepSeek).

Essa solução entrega a maior acurácia do mercado sem exigir a fricção de fotografar manualmente 70 faces por dado.

## What Changes

- **Guia Visual de Alinhamento Zenital (`web/`)**: Adiciona overlay na interface da câmera com indicador visual de área focal recomendada (target box) e orientação de ângulo zenital (~75° a 90°), reduzindo distorções de perspectiva.
- **Detecção de Região de Interesse (ROI) e Auto-Crop (`web/`)**: Aproveita o mapa de blocos com variação de movimento e diferença de cena estabilizada em `useMotionDetector` para calcular o bounding box do dado e gerar um recorte de alta resolução focado no dado, aplicando margem de segurança (padding de 30%).
- **Fallback de Captura**: Se o cálculo de bounding box for inconclusivo, o sistema envia o quadro completo original como fallback automático.
- **Motor Local de Visão Computacional (YOLO / ONNX Runtime) (`api/`)**: Adiciona um serviço de inferência local baseado em ONNX Runtime no backend Python para reconhecimento especializado de dados de RPG com latência ultrabaixa (~20ms) e sem custo de tokens.
- **Modo Híbrido de Reconhecimento (`api/`)**: Introduz estratégia híbrida onde o motor local é executado primeiro; caso a confiança seja inferior a um limiar configurável ou nenhum dado seja detectado, o sistema aciona automaticamente o fallback para o LLM multimodal com a imagem recortada.
- **Integração no Catálogo de Provedores (`api/` e `web/`)**: Adiciona o provedor `local_yolo` e a opção de modo híbrido no catálogo de provedores de visão (`providers.py`), permitindo ao usuário escolher entre inferência puramente local, híbrida ou LLM direto sem necessidade de chave de API para o modo local.

## Capabilities

### New Capabilities
<!-- Nenhuma nova capacidade primária criada; o escopo estende e aprimora as capacidades existentes do sistema. -->

### Modified Capabilities
- `roll-capture`: Adiciona requisitos para exibição de guia visual zenital na interface de captura, cálculo automático de Bounding Box / Crop da Região de Interesse (ROI) a partir dos blocos estabilizados com fallback para quadro completo, e envio da imagem focada em alta definição.
- `optical-dice-recognition`: Adiciona requisitos para processamento via motor local especializado (YOLO / ONNX), modo híbrido de inferência com fallback para LLM multimodal, e otimização da análise de imagens em close-up.
- `vision-provider-selection`: Adiciona o provedor local especializado (`local_yolo`) ao catálogo de provedores, sem exigência de chave de API do usuário, permitindo seleção no painel de configurações.

## Impact

- **Frontend (`web/`)**:
  - `web/app/hooks/useMotionDetector.ts` e `web/app/lib/motion.ts`: cálculo de bounding box e extração de crop de alta resolução.
  - `web/app/page.tsx`: overlay de enquadramento zenital e aviso de ângulo.
  - `web/app/components/SettingsModal.tsx`: suporte à seleção do provedor local e modo híbrido.
  - Testes do frontend (`web/__tests__/`).
- **Backend (`api/`)**:
  - Novo serviço `api/app/services/yolo_service.py` com carregamento de modelo via `onnxruntime` para inferência local de dados de RPG.
  - `api/app/services/vision_service.py`: otimização de prompt para close-up e integração com o orquestrador híbrido.
  - `api/app/providers.py` e `api/app/routes/recognition.py`: inclusão de `local_yolo` e modo híbrido.
  - Dependências adicionadas em `api/requirements.txt`: `onnxruntime` e utilitários de visão leve (Pillow/numpy).
  - Testes de backend (`api/tests/`).
- **Compatibilidade**: Total retrocompatibilidade com o schema de resposta JSON `RecognitionResult` e com o módulo Foundry VTT.
