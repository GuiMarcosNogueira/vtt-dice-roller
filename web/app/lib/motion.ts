// Análise de movimento sobre quadros reduzidos (160x120, RGBA).
// Cada quadro vira uma grade de blocos de 8x8 pixels com a média de cinza de cada um, o que
// torna a comparação imune a ruído do sensor e a deslocamentos de poucos pixels.

export const FRAME_WIDTH = 160;
export const FRAME_HEIGHT = 120;
export const BLOCK_SIZE = 8;
export const BLOCK_COLS = FRAME_WIDTH / BLOCK_SIZE;
export const BLOCK_ROWS = FRAME_HEIGHT / BLOCK_SIZE;
export const BLOCK_COUNT = BLOCK_COLS * BLOCK_ROWS;

// Fração de blocos que precisa mudar para contar como movimento (3 blocos de 300)
export const MIN_CHANGED_RATIO = 0.01;
// A partir daqui a imagem toda mudou: é a câmera (ou a luz), não um dado
export const GLOBAL_CHANGED_RATIO = 0.5;

export function blockMeans(rgba: Uint8ClampedArray): Float32Array {
  const sums = new Float32Array(BLOCK_COUNT);
  for (let y = 0; y < FRAME_HEIGHT; y++) {
    const blockRow = Math.floor(y / BLOCK_SIZE) * BLOCK_COLS;
    for (let x = 0; x < FRAME_WIDTH; x++) {
      const i = (y * FRAME_WIDTH + x) * 4;
      sums[blockRow + Math.floor(x / BLOCK_SIZE)] += (rgba[i] + rgba[i + 1] + rgba[i + 2]) / 3;
    }
  }
  const area = BLOCK_SIZE * BLOCK_SIZE;
  for (let b = 0; b < BLOCK_COUNT; b++) sums[b] /= area;
  return sums;
}

// Fração dos blocos cuja média de cinza mudou mais que `threshold` níveis
export function changedRatio(a: Float32Array, b: Float32Array, threshold: number): number {
  let changed = 0;
  for (let i = 0; i < BLOCK_COUNT; i++) {
    if (Math.abs(a[i] - b[i]) > threshold) changed++;
  }
  return changed / BLOCK_COUNT;
}

// Diferença média de cinza entre os quadros (alimenta o medidor de movimento)
export function meanDifference(a: Float32Array, b: Float32Array): number {
  let total = 0;
  for (let i = 0; i < BLOCK_COUNT; i++) total += Math.abs(a[i] - b[i]);
  return total / BLOCK_COUNT;
}

export interface BoundingBox {
  x: number; // 0..1 normalizado em relação à largura do quadro
  y: number; // 0..1 normalizado em relação à altura do quadro
  width: number; // 0..1
  height: number; // 0..1
}

// Calcula a região delimitadora (Bounding Box) dos blocos alterados com margem de segurança (padding).
// Retorna coordenadas normalizadas [0, 1] ou null se o movimento for nulo, insignificante ou global.
export function computeBoundingBox(
  baseline: Float32Array,
  current: Float32Array,
  threshold: number,
  paddingRatio: number = 0.3
): BoundingBox | null {
  let minCol = BLOCK_COLS;
  let maxCol = -1;
  let minRow = BLOCK_ROWS;
  let maxRow = -1;
  let changedCount = 0;

  for (let b = 0; b < BLOCK_COUNT; b++) {
    if (Math.abs(current[b] - baseline[b]) > threshold) {
      changedCount++;
      const col = b % BLOCK_COLS;
      const row = Math.floor(b / BLOCK_COLS);
      if (col < minCol) minCol = col;
      if (col > maxCol) maxCol = col;
      if (row < minRow) minRow = row;
      if (row > maxRow) maxRow = row;
    }
  }

  const ratio = changedCount / BLOCK_COUNT;
  if (ratio < MIN_CHANGED_RATIO || ratio >= GLOBAL_CHANGED_RATIO) {
    return null;
  }

  const rawX = (minCol * BLOCK_SIZE) / FRAME_WIDTH;
  const rawY = (minRow * BLOCK_SIZE) / FRAME_HEIGHT;
  const rawW = ((maxCol - minCol + 1) * BLOCK_SIZE) / FRAME_WIDTH;
  const rawH = ((maxRow - minRow + 1) * BLOCK_SIZE) / FRAME_HEIGHT;

  const padX = rawW * paddingRatio;
  const padY = rawH * paddingRatio;

  // Garante uma área envoltória com aspecto equilibrado (próximo de quadrado) para o dado
  const side = Math.max(rawW + 2 * padX, rawH + 2 * padY);
  const centerX = rawX + rawW / 2;
  const centerY = rawY + rawH / 2;

  let x = centerX - side / 2;
  let y = centerY - side / 2;

  if (x < 0) x = 0;
  if (y < 0) y = 0;
  if (x + side > 1) x = Math.max(0, 1 - side);
  if (y + side > 1) y = Math.max(0, 1 - side);

  const width = Math.min(side, 1 - x);
  const height = Math.min(side, 1 - y);

  // Validação de limites aceitáveis para um dado poliédrico
  if (width < 0.05 || height < 0.05 || width > 0.85 || height > 0.85) {
    return null;
  }

  return { x, y, width, height };
}
