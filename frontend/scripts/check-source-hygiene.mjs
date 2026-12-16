import { readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const MAX_LINES = 300;
const FRONTEND_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC_DIR = path.join(FRONTEND_DIR, 'src');
const ALLOWED_EXTS = new Set(['.ts', '.vue', '.css']);

function walk(dir, results = []) {
  for (const entry of readdirSync(dir)) {
    const fullPath = path.join(dir, entry);
    const stat = statSync(fullPath);
    if (stat.isDirectory()) {
      if (entry === 'generated') continue;
      walk(fullPath, results);
      continue;
    }
    const ext = path.extname(entry);
    if (!ALLOWED_EXTS.has(ext)) continue;
    if (entry.endsWith('.test.ts') || entry.endsWith('.d.ts')) continue;
    results.push(fullPath);
  }
  return results;
}

function countLines(filePath) {
  const content = readFileSync(filePath, 'utf8');
  if (!content) return 0;
  return content.split(/\r?\n/).length - (content.endsWith('\n') ? 1 : 0);
}

const violations = [];
for (const filePath of walk(SRC_DIR)) {
  const lineCount = countLines(filePath);
  if (lineCount > MAX_LINES) {
    violations.push({ file: path.relative(FRONTEND_DIR, filePath), lineCount });
  }
}

if (violations.length > 0) {
  violations.sort((a, b) => b.lineCount - a.lineCount);
  console.error(`源码行数超限（上限 ${MAX_LINES} 行）：`);
  for (const { file, lineCount } of violations) {
    console.error(`  ${lineCount} 行: ${file}`);
  }
  process.exit(1);
}

console.log(`源码规范检查通过：所有手写生产文件均 <= ${MAX_LINES} 行`);
