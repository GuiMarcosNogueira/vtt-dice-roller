# Tasks

## 1. Algoritmo de Bounding Box e Auto-Crop no Frontend (`web/`)

- [x] 1.1 Implementar em `web/app/lib/motion.ts` a função de cálculo de Bounding Box a partir dos blocos alterados entre a cena estabilizada e a referência, com padding proporcional de 30% e verificação de limites válidos de tamanho. Validar com testes unitários em `web/__tests__/motion.test.ts`.
- [x] 1.2 Atualizar o hook `web/app/hooks/useMotionDetector.ts` para extrair o recorte de alta resolução focado no dado através do canvas, mantendo fallback transparente para o quadro original (1280x720) caso a ROI seja inconclusiva. Validar com testes unitários em `web/__tests__/useMotionDetector.test.ts`.

## 2. Guia Visual Zenital e Seletor de Provedores na Interface (`web/`)

- [x] 2.1 Criar overlay de enquadramento zenital em `web/app/page.tsx`, exibindo retícula/área alvo centralizada no preview de vídeo e instrução orientando o posicionamento perpendicular da câmera (~75° a 90° em relação à mesa).
- [x] 2.2 Atualizar `web/app/components/SettingsModal.tsx` e `web/app/hooks/useProviders.ts` para suportar os provedores `local_yolo` e `hybrid`, ocultando campos de chave de API para ambos.
- [x] 2.3 Atualizar a suíte de testes de componentes e integração em `web/__tests__/page.test.tsx` e `web/__tests__/components.test.tsx` cobrindo a renderização do guia zenital e a persistência das novas opções de provedores.

## 3. Motor Local Especializado (YOLO / ONNX) e Orquestração Híbrida (`api/`)

- [x] 3.1 Adicionar dependência do `onnxruntime` em `api/requirements.txt` e implementar `api/app/services/yolo_service.py` com carregamento de modelo ONNX, pré-processamento de imagem recortada e mapeamento de saída para `DieType`, `value` e `confidence`.
- [x] 3.2 Atualizar `api/app/providers.py` adicionando `local_yolo` e `hybrid` ao catálogo de provedores de visão (`requires_user_key = False`), com seus respectivos metadados e modelos padrão.
- [x] 3.3 Atualizar `api/app/routes/recognition.py` implementando o pipeline de orquestração híbrida: execução prioritária de `local_yolo`, retorno imediato em alta confiança (>= 0.85) e fallback automático para o `VisionService` multimodal caso a confiança seja insuficiente.
- [x] 3.4 Refinar o System Prompt de `api/app/services/vision_service.py` para otimizar o reconhecimento de imagens em close-up de face zênite.
- [x] 3.5 Criar testes de unidade e integração em `api/tests/test_yolo_service.py`, `api/tests/test_recognition_providers.py` e `api/tests/test_providers.py` cobrindo o motor local e os cenários de fallback híbrido.

## 4. Verificação de Qualidade e Cobertura Global

- [x] 4.1 Executar a suíte de testes do frontend com `npm run test:coverage` em `web/`, verificando 100% de aprovação e cobertura de código > 95%.
- [x] 4.2 Executar a suíte de testes do backend com `pytest --cov=app --cov-branch --cov-report=term-missing` em `api/`, verificando 100% de aprovação e cobertura > 95%.
- [x] 4.3 Validar a especificação completa com `npx --yes @fission-ai/openspec validate --specs`.
