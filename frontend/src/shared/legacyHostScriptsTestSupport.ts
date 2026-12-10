import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';

/** 按真实模板清单读取经典宿主脚本，VM 调用方须逐份在同一上下文执行。 */
export function readCommonHostSources() {
  const template = readFileSync(resolve('../webui/templates/partials/scripts.html'), 'utf8');
  const files = [...template.matchAll(/filename='(js\/shared\/common(?:\/[^']+)?\.js)'/g)]
    .map(match => match[1]);
  if (!files.length || files.at(-1) !== 'js/shared/common.js') {
    throw new Error('模板缺少完整的公共宿主加载清单');
  }
  return files.map(file => ({file, source: readFileSync(resolve('../webui/static', file), 'utf8')}));
}
