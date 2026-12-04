# Spec Delta: roll-capture

## ADDED Requirements

### Requirement: Guia de enquadramento e orientação zenital
O sistema SHALL exibir na interface de vídeo um overlay visual com mira de enquadramento central (target zone) e instrução orientando o posicionamento da câmera em perspectiva zenital (entre 75° e 90° em relação à mesa).

#### Scenario: Visualização do guia zenital ativo
- **WHEN** o usuário abre a aplicação e o fluxo de vídeo da câmera está ativo
- **THEN** o sistema SHALL renderizar na tela o contorno demarcando a zona ideal de rolagem e a orientação textual de perspectiva zenital

#### Scenario: Ocultar ou colapsar guia após estabilização
- **WHEN** o usuário está com o fluxo estável e rola os dados
- **THEN** o sistema SHALL manter o guia visual de forma não obstrutiva, sem interferir no preview ou na detecção de movimento

### Requirement: Recorte automático de região de interesse (ROI) do dado
O sistema SHALL calcular o retângulo delimitador (bounding box) dos blocos com alteração de repouso em relação à cena de referência, extraindo um recorte em alta resolução centrado no dado com margem de segurança (padding).

#### Scenario: Recorte bem-sucedido de dado isolado
- **WHEN** o dado rola e se estabiliza em repouso gerando blocos alterados restritos e contíguos
- **THEN** o sistema SHALL calcular o bounding box delimitador, aplicar uma margem de segurança proporcional e gerar uma imagem recortada em alta resolução focada no dado para envio ao serviço de reconhecimento

#### Scenario: Fallback para quadro completo
- **WHEN** o cálculo do bounding box resultar em área indeterminada, nula, com dimensões menores que o limiar mínimo de um dado ou ocupando quase toda a tela
- **THEN** o sistema SHALL utilizar o quadro completo original de alta resolução como fallback automático para a análise
