# Design

## Context

Atualmente, o frontend em Next.js captura o quadro do vídeo em resolução cheia (1280x720) quando o hook `useMotionDetector` detecta repouso por 800ms. Essa imagem em Base64 é enviada ao backend FastAPI (`/recognition`), onde o `VisionService` utiliza a API de LLM multimodal configurada (Gemini, OpenRouter, DeepSeek).

Essa abordagem sofre de três problemas principais:
1. **Baixa densidade de pixels do dado**: O dado ocupa menos de 5% da imagem de 1280x720.
2. **Ambiguidade de perspectiva**: A falta de guia de ângulo faz com que o usuário posicione a câmera de forma oblíqua, confundindo faces laterais com a face zênite.
3. **Latência e dependência de nuvem**: LLMs levam ~1 segundo por inferência e exigem conexão ativa com a internet e cotas pagas.

Para atingir a maior acurácia com máxima performance, este design implementa uma **arquitetura híbrida de três camadas**: alinhamento físico zenital + recorte automático (crop) + motor local especializado (YOLO / ONNX) com fallback inteligente para LLM. Veja a motivação em `proposal.md`.

## Goals / Non-Goals

**Goals:**
- **Guia Zenital Visual**: Adicionar no frontend um overlay de mira e guia de ângulo orientando o usuário a manter o celular a ~75°-90° em relação à mesa.
- **Auto-Crop de Região de Interesse (ROI)**: Calcular no frontend o bounding box do dado estabilizado com padding de 30%, extraindo um recorte de alta resolução focado no dado antes do envio.
- **Motor Local Especializado (YOLO / ONNX Runtime)**: Implementar no backend um serviço de inferência local (`YoloService`) usando `onnxruntime` com modelo pré-treinado/otimizado para dados de RPG (`d4` a `d100`), executando em ~15-30ms com zero consumo de tokens.
- **Pipeline Híbrido com Fallback**: Permitir o modo de orquestração `hybrid`, onde o modelo local é executado primeiro; se a confiança for >= 0.85, responde imediatamente; se a confiança for menor ou inconclusiva, executa fallback transparente para o LLM multimodal.
- **Controle no Frontend**: Adicionar `local_yolo` e `hybrid` no seletor de provedores em `SettingsModal.tsx`.

**Non-Goals:**
- Não força o download de modelos pesados no navegador do celular (o ONNX roda no backend Python, garantindo leveza para navegadores mobile).
- Não quebra a interface de resposta `RecognitionResult` (mantém retrocompatibilidade estrita com o módulo Foundry VTT).

## Decisions

### Decisão 1: Execução do Motor Especializado (YOLO / ONNX) no Backend Python
- **Escolha**: O serviço de inferência ONNX (`YoloService`) roda no backend FastAPI (`api/app/services/yolo_service.py`), gerenciado em memória singleton no ciclo de vida da aplicação.
- **Racional**:
  - Evita que o navegador mobile do usuário precise baixar arquivos de pesos de rede neural (5MB a 20MB) via rede móvel e consumir memória RAM do celular.
  - O backend já é uma aplicação Python FastAPI que suporta perfeitamente `onnxruntime` (executável em CPU sem necessidade de GPU ou CUDA pesada).
  - Permite que qualquer cliente (web mobile, desktop, módulo Foundry) se beneficie da inferência ultrarrápida local.
- **Alternativa descartada**: Executar ONNX Web via WebGL no navegador. Descartada pelo impacto no carregamento inicial de smartphones mais modestos e consumo de bateria.

### Decisão 2: Arquitetura do Orquestrador Híbrido
- **Escolha**:
  - Se `provider == "local_yolo"`: executa exclusivamente o `YoloService`.
  - Se `provider == "hybrid"`: executa o `YoloService`. Se `confidence >= 0.85`, retorna o resultado local; caso contrário, despacha a imagem para o `VisionService` (LLM multimodal).
  - Se `provider in ("server", "openrouter", "deepseek")`: executa diretamente o `VisionService` com o prompt otimizado para recorte.
- **Racional**: Une o melhor dos dois mundos: velocidade instantânea e custo zero para dados padrão com o YOLO, e capacidade de leitura de dados exóticos ou situações ambíguas com o LLM.

```
                  Fluxo de Decisão no Backend (/recognition)
                                      |
                                      v
                             Provedor Escolhido?
                            /         |         \
                           /          |          \
                 "local_yolo"      "hybrid"      "server" / "openrouter"
                      |               |                   |
                      v               v                   |
               [ YoloService ]  [ YoloService ]           |
                      |               |                   |
               Sucesso / 422      Confianca?              |
                                  /       \               |
                            >= 0.85      < 0.85           |
                              /              \            |
                    Retorna Local             v           v
                                           [ VisionService (LLM) ]
                                                      |
                                                      v
                                                 Retorna LLM
```

### Decisão 3: Bounding Box e Auto-Crop no Cliente (Frontend)
- **Escolha**: O hook `useMotionDetector` identifica os blocos alterados contra a cena de referência (`baselineRef`) e extrai o recorte em canvas de alta resolução, aplicando 30% de margem (padding) em torno do dado.
- **Racional**: Reduz o payload base64 em quase 90% (de ~400KB para ~35KB), acelerando a transmissão para a API e alimentando o `YoloService` ou `VisionService` com foco total nos números.

### Decisão 4: Guia de Alinhamento Zenital via Overlay SVG
- **Escolha**: Um contorno visual com retícula de cantos (target box) no centro do vídeo e indicador de orientação zenital ("Mantenha a câmera apontada de cima para a mesa").
- **Racional**: Garante que o vetor normal da face superior do dado aponte diretamente para o sensor óptico da câmera, tornando o polígono da face superior o maior e mais plano visualmente.

## Risks / Trade-offs

- **[Risco] Tamanho e carregamento do modelo ONNX no backend**:
  *Mitigação*: Utilizar modelo quantizado/otimizado para inferência em CPU (tamanho aproximado entre 4MB e 12MB). Carregar os pesos na inicialização da API (lazy-load ou startup event) para latência zero na primeira requisição.
- **[Risco] Erro em ambiente sem modelo ONNX baixado (ex: CI básico)**:
  *Mitigação*: `YoloService` deve ter mecanismo gracioso de verificação: se o arquivo do modelo não estiver presente, emite log amigável e em modo híbrido faz fallback automático para o LLM.
- **[Risco] Crop muito rente cortar a borda de um d20**:
  *Mitigação*: Padding mínimo garantido de 30% em todos os eixos e proporção mínima quadrada.
